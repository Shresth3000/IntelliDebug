"""Static code analyzer.

Parses Python source code into an AST and collects information about
functions, function calls, variables, loops, conditions, cyclomatic
complexity, and a few potential problems (unused variables, possible
division by zero).
"""

import ast

from radon.complexity import cc_visit


def _is_nonzero_constant(node):
    """Return True if the node is a numeric literal that is not zero."""
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float, complex))
        and not isinstance(node.value, bool)
        and node.value != 0
    )


def _is_zero_constant(node):
    """Return True if the node is the numeric literal zero."""
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float, complex))
        and not isinstance(node.value, bool)
        and node.value == 0
    )


class CodeAnalyzer(ast.NodeVisitor):
    """AST visitor that gathers statistics and potential issues from code."""

    # Operators that can raise ZeroDivisionError
    DIVISION_OPS = (ast.Div, ast.FloorDiv, ast.Mod)

    def __init__(self):
        # Findings reported to the user (unused variables, division, ...)
        self.potential_errors = []
        self.parameters = []
        # Collected code elements
        self.functions = []
        self.function_calls = []
        self.variables = []
        self.loops = []
        self.conditions = []

        # Tracks the function currently being visited (None at module level).
        # Holds the variables assigned and the variables read inside it.
        self.current_scope = None
        

    # ------------------------------------------------------------------
    # Functions
    # ------------------------------------------------------------------
    def _visit_function(self, node):
        """Shared logic for regular and async function definitions."""
        self.functions.append({
            "name": node.name,
            "line": node.lineno,
        })

        # Save the enclosing scope so nested functions don't overwrite it
        previous_scope = self.current_scope

        # Start a fresh scope for this function
        self.current_scope = {
            "name": node.name,
            "variables": [],       # names assigned in this function
            "used_variables": [],  # names read in this function
            "parameters":[],
        }
        # Normal positional parameters
        for arg in node.args.args:
            self._add_parameter(arg, node.name)

        # Keyword-only parameters
        for arg in node.args.kwonlyargs:
            self._add_parameter(arg, node.name) 

        # *args
        if node.args.vararg:
            self._add_parameter(node.args.vararg, node.name)

        # **kwargs
        if node.args.kwarg:
            self._add_parameter(node.args.kwarg, node.name)
        # Visit the function body (fills in the scope above)
        self.generic_visit(node)

        # Any variable that was assigned but never read is flagged
        for variable in self.current_scope["variables"]:
            if variable["name"] not in self.current_scope["used_variables"]:
                self.potential_errors.append({
                    "error": "Potential unused variable",
                    "variable": variable["name"],
                    "line": variable["line"],
                    "function": node.name,
                    "severity": "Low",
                })
        for parameter in self.current_scope["parameters"]:
            if parameter not in self.current_scope["used_variables"]:
                self.potential_errors.append({
            "error": "Potential unused parameter",
            "parameter": parameter,
            "function": node.name,
            "line": node.lineno,
            "severity": "Low"
        })
        # Names read in this function may refer to variables of the enclosing
        # function (closures), so pass them up to avoid false "unused" reports
        if previous_scope is not None:

            local_names = {
            variable["name"]
            for variable in self.current_scope["variables"]
            }
            local_names.update(self.current_scope["parameters"])
            for name in self.current_scope["used_variables"]:

                if name not in local_names:
                     previous_scope["used_variables"].append(name)
        
        # Restore the enclosing scope
        self.current_scope = previous_scope
    def _add_parameter(self, arg, function_name):
            self.current_scope["parameters"].append(arg.arg)

            self.parameters.append({
            "name": arg.arg,
            "function": function_name,
            "line": arg.lineno
        })
    def visit_FunctionDef(self, node):
        """Handle a regular function definition."""
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node):
        """Handle an async function definition."""
        self._visit_function(node)

    def visit_Call(self, node):
        """Record every function call (e.g. print, obj.method)."""
        self.function_calls.append({
            "name": ast.unparse(node.func),
            "line": node.lineno,
        })
        self.generic_visit(node)

    # ------------------------------------------------------------------
    # Variables
    # ------------------------------------------------------------------
    def visit_Name(self, node):
        """Track variable assignments (Store) and usages (Load)."""
        if isinstance(node.ctx, ast.Store):
            # Variable is being assigned a value
            self.variables.append({
                "name": node.id,
                "line": node.lineno,
            })

            # Also record it in the current function scope, if any
            if self.current_scope is not None:
                self.current_scope["variables"].append({
                    "name": node.id,
                    "line": node.lineno,
                })

        elif isinstance(node.ctx, ast.Load):
            # Variable is being read; remember it for the unused-variable check
            if self.current_scope is not None:
                self.current_scope["used_variables"].append(node.id)

        self.generic_visit(node)

    # ------------------------------------------------------------------
    # Control flow
    # ------------------------------------------------------------------
    def visit_If(self, node):
        """Record an if statement."""
        self.conditions.append({
            "name": "If statement",
            "line": node.lineno,
        })
        self.generic_visit(node)

    def visit_For(self, node):
        """Record a for loop."""
        self.loops.append({
            "name": "For loop",
            "line": node.lineno,
        })
        self.generic_visit(node)

    def visit_AsyncFor(self, node):
        """Record an async for loop."""
        self.loops.append({
            "name": "Async for loop",
            "line": node.lineno,
        })
        self.generic_visit(node)

    def visit_While(self, node):
        """Record a while loop."""
        self.loops.append({
            "name": "While loop",
            "line": node.lineno,
        })
        self.generic_visit(node)

    # ------------------------------------------------------------------
    # Potential errors
    # ------------------------------------------------------------------
    def _check_division(self, node, divisor):
        """Flag a division unless the divisor is a nonzero literal."""
        if _is_nonzero_constant(divisor):
            return  # e.g. x / 2 can never divide by zero

        # A literal zero is a certain error; anything else is only a risk
        severity = "High" if _is_zero_constant(divisor) else "Medium"
        self.potential_errors.append({
            "error": "Potential division by zero",
            "line": node.lineno,
            "severity": severity,
        })

    def visit_BinOp(self, node):
        """Check /, // and % operations for a possible zero divisor."""
        if isinstance(node.op, self.DIVISION_OPS):
            self._check_division(node, node.right)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        """Check /=, //= and %= operations for a possible zero divisor."""
        if isinstance(node.op, self.DIVISION_OPS):
            self._check_division(node, node.value)
        self.generic_visit(node)


def analyze_code(source_code):
    """Analyze Python source code and return a report dictionary.

    Args:
        source_code: The Python source code as a string.

    Returns:
        A dict with status "syntax_error" (plus error details) if the code
        cannot be parsed, or status "success" with a summary and the lists
        of functions, calls, variables, loops, conditions, complexities
        and potential errors.
    """
    # Parse the source into an AST; report syntax errors instead of crashing
    try:
        tree = ast.parse(source_code)
    except SyntaxError as e:
        return {
            "status": "syntax_error",
            "error": e.msg,
            "line": e.lineno,
            "offset": e.offset,
        }

    # Walk the tree and collect information
    analyzer = CodeAnalyzer()
    analyzer.visit(tree)

    # High-level counts for quick reference
    summary = {
        "total_functions": len(analyzer.functions),
        "total_function_calls": len(analyzer.function_calls),
        "total_variables": len(analyzer.variables),
        "total_loops": len(analyzer.loops),
        "total_conditions": len(analyzer.conditions),
        "total_potential_errors": len(analyzer.potential_errors),
    }

    return {
        "status": "success",
        "summary": summary,
        "functions": analyzer.functions,
        "function_calls": analyzer.function_calls,
        "variables": analyzer.variables,
        "loops": analyzer.loops,
        "conditions": analyzer.conditions,
        "complexities": calculate_complexity(source_code),
        "potential_errors": analyzer.potential_errors,
        "parameters": analyzer.parameters,
    }


def calculate_complexity(source_code):
    """Compute cyclomatic complexity for each function/method using radon.

    Risk levels:
        1-5   -> Low
        6-10  -> Medium
        11+   -> High

    Args:
        source_code: The Python source code as a string.

    Returns:
        A list of dicts with name, complexity, risk and line number.
    """
    results = cc_visit(source_code)

    complexities = []

    for result in results:
        complexity = result.complexity

        # Classify the complexity score into a risk level
        if complexity <= 5:
            risk = "Low"
        elif complexity <= 10:
            risk = "Medium"
        else:
            risk = "High"

        complexities.append({
            "name": result.name,
            "complexity": complexity,
            "risk": risk,
            "line": result.lineno,
        })

    return complexities
