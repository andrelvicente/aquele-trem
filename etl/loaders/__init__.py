"""Data loaders for ETL pipeline outputs."""

from etl.loaders.parquet_writer import write_parquet, write_quality_report

__all__ = ["write_parquet", "write_quality_report"]
