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


try:
    first_number = float(input("Первое число: "))
    operation = input("Операция (+, -, *, /): ").strip()
    second_number = float(input("Второе число: "))

    result = calculate(first_number, operation, second_number)
    print("Результат:", result)
except ValueError as error:
    print("Ошибка:", error)
except ZeroDivisionError as error:
    print("Ошибка:", error)
