from models.employee import Employee

# Temporary hardcoded master data. Will be replaced by a SQLite-backed
# implementation later; callers only depend on get_all().
EMPLOYEES = [
    Employee(
        name="Siti Aminah, S.Farm., Apt.",
        nip="198505052010012001",
        rank="Penata Muda",
        group="III/a",
        position="Apoteker Ahli Pertama",
    ),
    Employee(
        name="Ahmad Fauzi, S.Farm., Apt.",
        nip="199001012015031002",
        rank="Penata Muda Tk. I",
        group="III/b",
        position="Apoteker Ahli Pertama",
    ),
]


class EmployeeRepository:
    def get_all(self) -> list[Employee]:
        return EMPLOYEES
