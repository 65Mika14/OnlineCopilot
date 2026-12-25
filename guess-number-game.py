import random
import tkinter as tk
from tkinter import messagebox


class GuessNumberGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Угадай число")
        self.root.resizable(False, False)
        self.new_game()

        tk.Label(root, text="Я загадал число от 1 до 100").pack(pady=(16, 8))

        self.entry = tk.Entry(root, justify="center", font=("Arial", 14), width=12)
        self.entry.pack()
        self.entry.bind("<Return>", lambda event: self.check_guess())

        tk.Button(root, text="Проверить", command=self.check_guess).pack(pady=8)
        self.hint = tk.Label(root, text="Введи число и нажми Enter")
        self.hint.pack(pady=4)

        self.counter = tk.Label(root, text="")
        self.counter.pack(pady=(4, 12))
        self.update_counter()

    def new_game(self):
        self.secret = random.randint(1, 100)
        self.attempts = 0

    def update_counter(self):
        self.counter.config(text=f"Попыток: {self.attempts}")

    def check_guess(self):
        try:
            guess = int(self.entry.get())
            if not 1 <= guess <= 100:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Ошибка", "Введи целое число от 1 до 100.")
            return

        self.attempts += 1
        self.update_counter()

        if guess < self.secret:
            self.hint.config(text="Моё число больше ↑")
        elif guess > self.secret:
            self.hint.config(text="Моё число меньше ↓")
        else:
            messagebox.showinfo("Победа!", f"Угадал за {self.attempts} попыток!")
            self.new_game()
            self.hint.config(text="Новая игра! Введи число от 1 до 100")
            self.update_counter()

        self.entry.delete(0, tk.END)
        self.entry.focus_set()


root = tk.Tk()
game = GuessNumberGame(root)
root.mainloop()
