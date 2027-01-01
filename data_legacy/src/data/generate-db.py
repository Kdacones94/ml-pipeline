import random
import sqlalchemy
import yaml
from faker import Faker
from sqlalchemy import *

# Initialize Faker and seed
fake = Faker()


def load_schema(file_path: str) -> dict:
    with open("../schema.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def map_sql_type(type_str: str):
    """Maps YAML SQL data types to SQLAlchemy column types."""
    t = type_str.upper()
    if "INT" in t:
        return sqlalchemy.INTEGER()
    elif "FLOAT" in t or "DECIMAL" in t:
        return sqlalchemy.FLOAT()
    elif "DATETIME" in t:
        return sqlalchemy.DATETIME()
    elif "DATE" in t:
        return sqlalchemy.DATE()
    elif "TEXT" in t:
        return sqlalchemy.TEXT()
    elif "VARCHAR" in t:
        return sqlalchemy.String()
    elif "BOOL" in t:
        return sqlalchemy.Boolean()
    else:
        return sqlalchemy.String(255)


def resolve_generator(col_def: dict):
    """Maps generator specifications in YAML to executable Python callables."""
    gen = col_def.get("generator")
    params = col_def.get("params", {})

    if gen == "random_choice":
        choices = col_def.get("choices")
        weights = col_def.get("weights", None)
        return lambda: random.choices(choices, weights=weights, k=1)[0]

    elif gen.startswith("faker."):
        method_name = gen.split(".")[1]
        faker_func = getattr(fake, method_name)
        return lambda: faker_func(**params)

    else:
        # Fallback default generator
        return lambda: fake.word()


def generate_synthetic_data(
    schema_path: str, db_url: str = "sqlite:///clinical_trial.db"
):
    """Generates synthetic data based on the provided YAML schema and populates the database.
    Args:
        schema_path (str): _description_
        db_url (str): _description_. Defaults to "sqlite:///clinical_trial.db".
    """
    schema = load_schema(schema_path)
    global_seed = schema.get("seed", 10000)

    # Set random seeds for reproducibility
    random.seed(global_seed)
    Faker.seed(global_seed)

    engine = sqlalchemy.create_engine(db_url)
    metadata = sqlalchemy.MetaData()

    tables_config = schema.get("tables", [])
    sqlalchemy_tables = {}
    column_generators = {}

    # Step 1: Define tables and columns dynamically from YAML metadata
    for tbl_def in tables_config:
        tbl_name = tbl_def["name"]
        columns = []
        column_generators[tbl_name] = {}

        for col in tbl_def["columns"]:
            col_name = col["name"]
            sa_type = map_sql_type(col["type"])

            columns.append(
                sqlalchemy.Column(
                    col_name,
                    sa_type,
                    primary_key=col.get("primary_key", False),
                    nullable=col.get("nullable", True),
                    unique=col.get("unique", False),
                )
            )
            column_generators[tbl_name][col_name] = resolve_generator(col)

        sqlalchemy_tables[tbl_name] = sqlalchemy.Table(tbl_name, metadata, *columns)

    # Step 2: Create all database tables
    metadata.create_all(engine)

    # Step 3: Populate tables in topological/dependency order
    # (Dimensions first, followed by facts and workflow tables)
    with engine.begin() as conn:
        for tbl_def in tables_config:
            tbl_name = tbl_def["name"]
            num_rows = tbl_def.get("rows", 100)
            table_obj = sqlalchemy_tables[tbl_name]
            generators = column_generators[tbl_name]

            print(f"Generating {num_rows} rows for table '{tbl_name}'...")
            batch_data = []

            for _ in range(num_rows):
                row_data = {
                    col_name: gen_func() for col_name, gen_func in generators.items()
                }
                batch_data.append(row_data)

            # Insert batch in transactions
            if batch_data:
                conn.execute(table_obj.insert(), batch_data)

    print(f"\nSuccessfully generated and populated all tables into '{db_url}'!")


if __name__ == "__main__":
    generate_synthetic_data("/home/kyle/ml-pipeline/src/data/schemas/schema.yaml")
