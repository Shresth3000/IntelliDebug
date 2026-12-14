import ast
from radon.complexity import cc_visit
class CodeAnalyzer(ast.NodeVisitor):
    
    def __init__(self):
       
        self.potential_errors = []
        self.functions=[]
        self.function_calls=[]
        self.variables=[]
        self.loops=[]
        self.conditions=[]
        self.current_scope = None
    def visit_FunctionDef(self, node):
        self.functions.append({
        "name": node.name,
        "line": node.lineno
        })

        previous_scope = self.current_scope

        self.current_scope = {
        "name": node.name,
        "variables": [],
        "used_variables": []
        }

        self.generic_visit(node)

        for variable in self.current_scope["variables"]:

            if variable["name"] not in self.current_scope["used_variables"]:

                self.potential_errors.append({
                "error": "Potential unused variable",
                "variable": variable["name"],
                "line": variable["line"],
                "function": node.name,
                "severity": "Low"
                })

        self.current_scope = previous_scope
    def visit_Call(self, node):
        self.function_calls.append({
            "name": ast.unparse(node.func),
            "line": node.lineno
        })
        self.generic_visit(node)
        
    def visit_Name(self, node):

        if isinstance(node.ctx, ast.Store):

            self.variables.append({
            "name": node.id,
            "line": node.lineno
        })

            if self.current_scope is not None:
                self.current_scope["variables"].append({
                "name": node.id,
                "line": node.lineno
            })

        elif isinstance(node.ctx, ast.Load):

            if self.current_scope is not None:
                self.current_scope["used_variables"].append(node.id)

        self.generic_visit(node)
    def visit_If(self, node):
        self.conditions.append({
                "name": "If statement",
                "line": node.lineno
            })
        self.generic_visit(node)
    def visit_For(self, node):
        self.loops.append({
                    "name": "For loop",
                    "line": node.lineno
                })
        self.generic_visit(node)
    def visit_While(self, node):
        self.loops.append({
                        "name": "While loop",
                        "line": node.lineno
                    })
        self.generic_visit(node)
    def visit_BinOp(self, node):
        if isinstance(node.op, ast.Div):
            self.potential_errors.append({
                "error": "Potential division by zero",
                "line": node.lineno,
                "severity": "Medium"
            })
        self.generic_visit(node)

def analyze_code(source_code):
    try:
        tree = ast.parse(source_code)

    except SyntaxError as e:
        return {
            "status": "syntax_error",
            "error": e.msg,
            "line": e.lineno,
            "offset": e.offset
        }

    analyzer=CodeAnalyzer()
    analyzer.visit(tree)
    
    
    summary = {
    "total_functions": len(analyzer.functions),
    "total_function_calls": len(analyzer.function_calls),
    "total_variables": len(analyzer.variables),
    "total_loops": len(analyzer.loops),
    "total_conditions": len(analyzer.conditions),
    "total_potential_errors": len(analyzer.potential_errors)
    
    }
    return{
        "status": "success",
        "summary": summary,
        "functions":analyzer.functions,
        "function_calls":analyzer.function_calls,
        "variables":analyzer.variables,
        "loops":analyzer.loops,
        "conditions":analyzer.conditions,
        "complexities":calculate_complexity(source_code),
        "potential_errors":analyzer.potential_errors
    }
    
def calculate_complexity(source_code):
    results = cc_visit(source_code)

    complexities = []

    for result in results:

        complexity = result.complexity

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
            "line": result.lineno
        })

    return complexities