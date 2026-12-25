import random
import tkinter as tk
from tkinter import ttk


class GuessNumberGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Угадай число")
        self.root.resizable(False, False)
        self.root.configure(bg="#f1f5f9")

        self.max_attempts = 5

        style = ttk.Style()
        style.configure("TButton", font=("Arial", 11), padding=8)
        style.configure("TLabel", background="#f1f5f9", font=("Arial", 12))

        ttk.Label(
            root, text="Угадай число", font=("Arial", 20, "bold")
        ).pack(padx=30, pady=(25, 8))

        ttk.Label(
            root, text=f"Я загадал число от 1 до 100. У тебя {self.max_attempts} попыток."
        ).pack(padx=20, pady=5)

        self.entry = ttk.Entry(root, justify="center", font=("Arial", 14), width=12)
        self.entry.pack(pady=12)
        self.entry.bind("<Return>", self.check_guess)

        self.message = ttk.Label(root, text="Введи число и нажми «Проверить».")
        self.message.pack(pady=8)

        self.attempts_label = ttk.Label(root, text="")
        self.attempts_label.pack(pady=4)

        buttons = ttk.Frame(root)
        buttons.pack(pady=(10, 22))

        self.guess_button = ttk.Button(
            buttons, text="Проверить", command=self.check_guess
        )
        self.guess_button.pack(side="left", padx=5)

        ttk.Button(buttons, text="Заново", command=self.restart).pack(
            side="left", padx=5
        )

        self.restart()

    def restart(self):
        self.secret_number = random.randint(1, 100)
        self.attempts_left = self.max_attempts
        self.entry.config(state="normal")
        self.guess_button.config(state="normal")
        self.entry.delete(0, tk.END)
        self.message.config(text="Введи число и нажми «Проверить».")
        self.update_attempts()
        self.entry.focus()

    def update_attempts(self):
        self.attempts_label.config(
            text=f"Осталось попыток: {self.attempts_left}"
        )

    def check_guess(self, event=None):
        value = self.entry.get().strip()

        try:
            guess = int(value)
            if not 1 <= guess <= 100:
                raise ValueError
        except ValueError:
            self.message.config(text="Введи целое число от 1 до 100.")
            return

        self.attempts_left -= 1
        self.update_attempts()
        self.entry.delete(0, tk.END)

        if guess == self.secret_number:
            self.message.config(text="Угадал! 🎉")
            self.end_game()
        elif self.attempts_left == 0:
            self.message.config(
                text=f"Попытки закончились. Было загадано число {self.secret_number}."
            )
            self.end_game()
        elif guess < self.secret_number:
            self.message.config(text="Моё число больше.")
        else:
            self.message.config(text="Моё число меньше.")

    def end_game(self):
        self.entry.config(state="disabled")
        self.guess_button.config(state="disabled")


if __name__ == "__main__":
    window = tk.Tk()
    GuessNumberGame(window)
    window.mainloop()
