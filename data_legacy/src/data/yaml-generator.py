import random
import uuid
import yaml
from faker import Faker
from sqlalchemy import Column, DateTime, MetaData, String, Table, create_engine, Boolean

fake = Faker()
Faker.seed(42)

def load_schema(file_path: str) -> dict:
    with open(file_path, "r") as f:
        return yaml.safe_load(f)

def resolve_generator(col_def: dict):
    """Maps YAML generator definitions to Python/Faker callables."""
    gen_type = col_def.get("generator")
    
    if gen_type == "uuid4":
        return lambda: str(uuid.uuid4())
    elif gen_type == "random_choice":
        choices = col_def.get("choices")
        weights = col_def.get("weights")
        return lambda: random.choices(choices, weights=weights, k=1)[0]
    elif gen_type.startswith("faker."):
        method_name = gen_type.split(".")[1]
        faker_func = getattr(fake, method_name)
        params = col_def.get("params", {})
        return lambda: faker_func(**params)
    else:
        raise ValueError(f"Unknown generator type: {gen_type}")

def generate_mock_data(schema_path: str, db_url: str = "sqlite:///mock_data.db"):
    schema = load_schema(schema_path)
    
    # Set random seed if provided
    if "seed" in schema:
        random.seed(schema["seed"])
        Faker.seed(schema["seed"])

    # Setup database connection
    engine = create_engine(db_url)
    metadata = MetaData()
    
    # Dynamically build SQLAlchemy table from YAML schema
    columns = []
    generators = {}
    
    for col in schema["columns"]:
        col_name = col["name"]
        col_type = col["type"].lower()
        
        # Map basic types
        if "uuid" in col_type or "varchar" in col_type:
            sa_type = String(255)
        elif "boolean" in col_type:
            sa_type = Boolean()
        elif "timestamp" in col_type or "date" in col_type:
            sa_type = DateTime()
        else:
            sa_type = String(255)
            
        columns.append(
            Column(
                col_name,
                sa_type,
                primary_key=col.get("primary_key", False),
                nullable=col.get("nullable", True),
                unique=col.get("unique", False)
            )
        )
        generators[col_name] = resolve_generator(col)

    table = Table(schema["table"], metadata, *columns)
    metadata.create_all(engine)

    # Generate rows
    num_rows = schema.get("rows", 100)
    data_batch = []
    
    for _ in range(num_rows):
        row_data = {col_name: gen_func() for col_name, gen_func in generators.items()}
        data_batch.append(row_data)

    # Insert into database in transactions
    with engine.begin() as conn:
        conn.execute(table.insert(), data_batch)
        
    print(f"Successfully generated and inserted {num_rows} rows into table '{schema['table']}'.")

if __name__ == "__main__":
    generate_mock_data("user_schema.yaml")