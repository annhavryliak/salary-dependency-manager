import tkinter as tk
from tkinter import ttk, messagebox
from controllers.salary_controller import SalaryController
from views.rule_editor import RuleEditor
import csv
from tkinter import filedialog


class MainView:
    def __init__(self, root, controller):
        self.root = root
        self.root.title('Salary Dependency Manager')
        self.controller = controller

        # Верхній фрейм для введення даних
        self.frame_top = tk.Frame(root)
        self.frame_top.pack(pady=10)

        self.entry_position = tk.Entry(self.frame_top)
        self.entry_position.grid(row=0, column=0)

        self.button_add = tk.Button(self.frame_top, text="Додати посаду", command=self.add_position)
        self.button_add.grid(row=0, column=1)

        self.button_delete = tk.Button(self.frame_top, text="Видалити посаду", command=self.delete_position)
        self.button_delete.grid(row=0, column=2)

        self.button_save = tk.Button(self.frame_top, text="Зберегти", command=self.save_to_csv)
        self.button_save.grid(row=0, column=3)

        self.button_load = tk.Button(self.frame_top, text="Завантажити", command=self.load_from_csv)
        self.button_load.grid(row=0, column=4)

        # Таблиця для відображення посад
        self.tree = ttk.Treeview(root, columns=("Посада", "ЗП1", "Бонус1", "Сума1", "ЗП2", "Бонус2", "Сума2", "ЗП3", "Бонус3", "Сума3", "ЗП4", "Бонус4", "Сума4"), show='headings')
        for col in self.tree['columns']:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.tree.bind('<Double-1>', self.open_rule_editor)


    def add_position(self):
        name = self.entry_position.get().strip()
        if not name:
            messagebox.showerror("Помилка", "Назва посади не може бути порожньою.")
            return
        try:
            self.controller.add_position(name)
            self.update_tree()
        except ValueError as e:
            messagebox.showerror("Помилка", str(e))

    def delete_position(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showerror("Помилка", "Оберіть посаду для видалення.")
            return

        name = self.tree.item(selected_item)['values'][0]
        try:
            self.controller.remove_position(name)
            messagebox.showinfo("Успіх", f"Посаду '{name}' видалено.")
            self.update_tree()
        except ValueError as e:
            messagebox.showerror("Помилка", str(e))

    def update_tree(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        for name, position in self.controller.positions.items():
            row_data = [name]
            for level in range(4):
                salary_data = position.get_salary_data(level)
                total = salary_data['base_salary'] + salary_data['bonus']
                row_data.extend([salary_data['base_salary'], salary_data['bonus'], total])
            self.tree.insert('', 'end', values=row_data)

    def open_rule_editor(self, event):
        item = self.tree.selection()[0]
        position_name = self.tree.item(item)['values'][0]
        RuleEditor(self.root, self.controller, position_name)

    def save_to_csv(self):
        import csv
        from tkinter import filedialog

        file_path = filedialog.asksaveasfilename(defaultextension=".csv",
                                                 filetypes=[("CSV files", "*.csv")],
                                                 title="Зберегти як...")
        if not file_path:
            return

        try:
            with open(file_path, mode='w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)

                headers = ["Посада"]
                for i in range(1, 5):
                    headers.extend([
                        f"ЗП{i}", f"Бонус{i}",
                        f"ФормулаЗП{i}", f"ФормулаБонус{i}",
                        f"ЗалежністьВід{i}", f"Рівень{i}"
                    ])
                writer.writerow(headers)

                for name, position in self.controller.positions.items():
                    row = [name]
                    for level in range(4):
                        data = position.get_salary_data(level)
                        row.extend([
                            data['base_salary'],
                            data['bonus'],
                            data['formula_salary'] if data['formula_salary'] else '',
                            data['formula_bonus'] if data['formula_bonus'] else '',
                            data['from_position'] if data['from_position'] else '-',
                            data['from_level'] if data['from_level'] else '-'
                        ])
                    writer.writerow(row)

            messagebox.showinfo("Успіх", f"Дані збережено у файл:\n{file_path}")

        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося зберегти файл:\n{e}")

    def load_from_csv(self):
        file_path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")], title="Виберіть CSV-файл")
        if not file_path:
            return

        try:
            with open(file_path, mode='r', encoding='utf-8') as file:
                reader = csv.reader(file)
                headers = next(reader)

                self.controller.positions.clear()
                self.controller.dependencies.clear()

                for row in reader:
                    name = row[0]
                    self.controller.add_position(name)

                    for i in range(4):
                        base_salary = float(row[1 + i * 6])
                        bonus = float(row[2 + i * 6])
                        formula_salary = row[3 + i * 6].strip()
                        formula_bonus = row[4 + i * 6].strip()
                        from_position = row[5 + i * 6].strip()
                        from_level = row[6 + i * 6].strip()

                        position = self.controller.get_position_data(name)
                        position.set_base_salary(i, base_salary)
                        position.set_bonus(i, bonus)

                        if formula_salary or formula_bonus or from_position != '-' or from_level != '-':
                            from_position = None if from_position == '-' else from_position
                            from_level = None if from_level == '-' else int(from_level)

                            position.set_dependency(i + 1, from_position, from_level, formula_salary, formula_bonus)

                            if from_position and from_level:
                                self.controller.add_dependency(from_position, from_level, name, i + 1, formula_salary,
                                                               formula_bonus)

            self.controller.calculate_salaries()
            self.update_tree()
            messagebox.showinfo("Успіх", "Дані успішно завантажено.")

        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося завантажити файл:\n{e}")


if __name__ == '__main__':
    root = tk.Tk()
    app = MainView(root)
    root.mainloop()
