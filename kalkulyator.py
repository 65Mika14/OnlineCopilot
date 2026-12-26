def calculate(a, operator, b):
    if operator == "+":
        return a + b
    if operator == "-":
        return a - b
    if operator == "*":
        return a * b
    if operator == "/":
        if b == 0:
            raise ZeroDivisionError("На ноль делить нельзя.")
        return a / b
    raise ValueError("Неизвестная операция.")


print("Калькулятор: +, -, *, /. Для выхода введите «выход».")

while True:
    expression = input("Введите выражение (например, 12 / 3): ").strip()

    if expression.lower() == "выход":
        print("До встречи!")
        break

    try:
        left, operator, right = expression.split()
        result = calculate(float(left), operator, float(right))
        print(f"Результат: {result:g}")
    except ZeroDivisionError as error:
        print(error)
    except ValueError as error:
        print(f"Ошибка: {error}")
    except Exception:
        print("Введите выражение в формате: число операция число.")
