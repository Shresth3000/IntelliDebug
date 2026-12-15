from app.engines.static_analyzer import analyze_code

code = """
def outer(a, b):
    x = 10

    def inner():
        print(x)
        print(a)

    return inner
"""

result = analyze_code(code)

print("\\n========== NESTED SCOPE TEST ==========")
print(result)

print("\\n========== EXPECTED RESULTS ==========")

print("Total functions: 2")
print("Total parameters: 2")
print("Expected unused parameter: b")
print("Expected unused variables: None")
print("Expected function calls: print, print")
print("Expected functions: outer, inner")

print("\\n========== VALIDATION ==========")

errors = result["potential_errors"]

unused_parameters = [
    error["parameter"]
    for error in errors
    if error["error"] == "Potential unused parameter"
]

unused_variables = [
    error["variable"]
    for error in errors
    if error["error"] == "Potential unused variable"
]

assert result["summary"]["total_functions"] == 2
assert unused_parameters == ["b"]
assert unused_variables == []

print("PASS: Nested function detection")
print("PASS: Closure variable detection")
print("PASS: Closure parameter detection")
print("PASS: Unused parameter detection")
print("PASS: No false unused-variable warnings")

print("\\nALL TESTS PASSED!")