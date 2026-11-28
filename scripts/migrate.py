"""Apply reviewed Alembic migrations to an explicitly selected database."""
import os
from pathlib import Path
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
load_dotenv()
if not os.environ.get("DATABASE_URL"):
    raise SystemExit("Set DATABASE_URL explicitly")
root=Path(__file__).resolve().parents[1]
cfg=Config()
cfg.set_main_option("script_location",str(root/"migrations"))
command.upgrade(cfg,"head")
print("RentCalc schema upgraded to Alembic head")
