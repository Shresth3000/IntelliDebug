from app.engines.static_analyzer import analyze_code

code = """
def example(a, b=10, *args, c, **kwargs):
    result = a + b
    return result
"""
result = analyze_code(code)

print(result)