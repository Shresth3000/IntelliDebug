from app.engines.static_analyzer import analyze_code

code = """
def calculate(a, b, c):
    result = a + c
    return result
"""
result = analyze_code(code)

print(result)