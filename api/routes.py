from fastapi import APIRouter, UploadFile, File
from fastapi.responses import Response
from controllers.salary_controller import SalaryController
from pydantic import BaseModel

import csv
import io

router = APIRouter()
controller = SalaryController()

class PositionInput(BaseModel):
    name: str

@router.post("/positions/")
def add_position(data: PositionInput):
    controller.add_position(data.name)
    return {"message": f"Посаду '{data.name}' додано"}

@router.delete("/positions/{name}")
def delete_position(name: str):
    controller.remove_position(name)
    return {"message": f"Посаду '{name}' видалено"}

@router.get("/positions/")
def get_positions():
    return controller.positions

@router.get("/export/")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    headers = ["Посада"] + [f"{x}{i}" for i in range(1, 5) for x in ["ЗП", "Бонус", "ФормулаЗП", "ФормулаБонус", "ЗалежністьВід", "Рівень"]]
    writer.writerow(headers)

    for name, pos in controller.positions.items():
        row = [name]
        for level in range(4):
            d = pos.get_salary_data(level)
            row.extend([
                d['base_salary'],
                d['bonus'],
                d['formula_salary'],
                d['formula_bonus'],
                d['from_position'] or '-',
                d['from_level'] or '-'
            ])
        writer.writerow(row)

    return Response(content=output.getvalue(), media_type="text/csv")

@router.post("/import/")
async def import_csv(file: UploadFile = File(...)):
    content = await file.read()
    lines = content.decode('utf-8').splitlines()
    reader = csv.reader(lines)
    headers = next(reader)

    controller.positions.clear()
    controller.dependencies.clear()

    for row in reader:
        name = row[0]
        controller.add_position(name)
        for i in range(4):
            base = float(row[1 + i * 6])
            bonus = float(row[2 + i * 6])
            fs = row[3 + i * 6]
            fb = row[4 + i * 6]
            fp = row[5 + i * 6]
            fl = row[6 + i * 6]

            pos = controller.get_position_data(name)
            pos.set_base_salary(i, base)
            pos.set_bonus(i, bonus)

            if fp != '-' and fl != '-':
                pos.set_dependency(i + 1, fp, int(fl), fs, fb)
                controller.add_dependency(fp, int(fl), name, i + 1, fs, fb)

    controller.calculate_salaries()
    return {"message": "Дані успішно імпортовано"}
