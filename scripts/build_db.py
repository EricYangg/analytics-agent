"""Load the Parquet files in data/marts/ into one DuckDB file."""
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parent.parent / "data"


def main() -> None:
    db_path = DATA / "warehouse.duckdb"
    db_path.unlink(missing_ok=True)
    with duckdb.connect(str(db_path)) as con:
        for file in sorted((DATA / "marts").glob("*.parquet")):
            con.execute(
                f'create table "{file.stem}" as select * from read_parquet(?)', [str(file)]
            )
            rows = con.execute(f'select count(*) from "{file.stem}"').fetchone()[0]
            print(f"{file.stem:24s} {rows:>7,} rows")


if __name__ == "__main__":
    main()
