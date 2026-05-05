from sqlalchemy.orm import sessionmaker

from shared.config.environment import load_environment
from shared.database.connection import get_database_engine
from shared.database.models.employees import Employee


class EmployeeService:
	@staticmethod
	def _get_session():
		load_environment()
		engine = get_database_engine()
		SessionLocal = sessionmaker(bind=engine)
		return SessionLocal()

	@classmethod
	def get_employee_full_names(cls) -> list[dict]:
		with cls._get_session() as session:
			employees = session.query(Employee).order_by(Employee.full_name.asc()).all()
			return [
				{
					"id": str(employee.id),
					"employee_code": employee.employee_code,
					"full_name": employee.full_name,
				}
				for employee in employees
			]