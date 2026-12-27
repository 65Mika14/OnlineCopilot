def calculate():
    print("Калькулятор. Введите выражение, например: 12 * 3")
    print("Для выхода введите «выход».")

    while True:
        expression = input("> ").strip()

        if expression.lower() in ("выход", "exit", "quit"):
            print("До встречи!")
            break

        parts = expression.split()
        if len(parts) != 3:
            print("Введите выражение в формате: число оператор число")
            continue

        left, operator, right = parts

        try:
            a = float(left)
            b = float(right)

            if operator == "+":
                result = a + b
            elif operator == "-":
                result = a - b
            elif operator == "*":
                result = a * b
            elif operator == "/":
                if b == 0:
                    print("На ноль делить нельзя.")
                    continue
                result = a / b
            else:
                print("Неизвестный оператор. Используйте +, -, * или /.")
                continue

            print(result)

        except ValueError:
            print("Пожалуйста, введите числа.")


if __name__ == "__main__":
    calculate()
