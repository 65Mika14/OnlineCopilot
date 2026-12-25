import random
import tkinter as tk
from tkinter import ttk


class GuessingGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Угадай число")
        self.root.resizable(False, False)

        self.secret = random.randint(1, 100)
        self.attempts = 0

        ttk.Label(
            root, text="Я загадал число от 1 до 100",
            font=("Arial", 16)
        ).pack(padx=24, pady=(20, 12))

        self.entry = ttk.Entry(root, font=("Arial", 14), justify="center")
        self.entry.pack(padx=24, pady=6)
        self.entry.bind("<Return>", lambda event: self.check_guess())

        ttk.Button(root, text="Проверить", command=self.check_guess).pack(pady=8)

        self.message = ttk.Label(root, text="Введи число и нажми Enter")
        self.message.pack(padx=24, pady=8)

        self.counter = ttk.Label(root, text="Попыток: 0")
        self.counter.pack(pady=(0, 12))

        ttk.Button(root, text="Новая игра", command=self.new_game).pack(pady=(0, 18))
        self.entry.focus()

    def check_guess(self):
        try:
            guess = int(self.entry.get())
        except ValueError:
            self.message.config(text="Введи целое число.")
            return

        if not 1 <= guess <= 100:
            self.message.config(text="Число должно быть от 1 до 100.")
            return

        self.attempts += 1
        self.counter.config(text=f"Попыток: {self.attempts}")

        if guess < self.secret:
            self.message.config(text="Моё число больше ↑")
        elif guess > self.secret:
            self.message.config(text="Моё число меньше ↓")
        else:
            self.message.config(text=f"Угадал! 🎉 Это было число {self.secret}!")
        self.entry.delete(0, tk.END)

    def new_game(self):
        self.secret = random.randint(1, 100)
        self.attempts = 0
        self.message.config(text="Новое число загадано. Попробуй угадать!")
        self.counter.config(text="Попыток: 0")
        self.entry.delete(0, tk.END)
        self.entry.focus()


root = tk.Tk()
GuessingGame(root)
root.mainloop()
