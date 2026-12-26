def calculate():
    print("Калькулятор. Введите q, чтобы выйти.")

    while True:
        first = input("\nПервое число: ").strip()
        if first.lower() == "q":
            print("До встречи!")
            break

        operation = input("Операция (+, -, *, /): ").strip()
        second = input("Второе число: ").strip()

        try:
            a = float(first)
            b = float(second)

            if operation == "+":
                result = a + b
            elif operation == "-":
                result = a - b
            elif operation == "*":
                result = a * b
            elif operation == "/":
                if b == 0:
                    print("На ноль делить нельзя.")
                    continue
                result = a / b
            else:
                print("Неизвестная операция.")
                continue

            print(f"Результат: {result:g}")

        except ValueError:
            print("Введите корректные числа.")


if __name__ == "__main__":
    calculate()
