from app.engines.static_analyzer import analyze_code

code = """
def function_one():
    x = 10
    print(x)

def function_two():
    x = 20
"""
result = analyze_code(code)

print(result)