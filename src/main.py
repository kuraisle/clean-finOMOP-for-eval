from pathlib import Path
import polars as pl
from polars.dataframe import DataFrame
from config import Config

settings = Config()

mapping_schema = {
        "sourceCode": pl.String,
        "sourceName": pl.String,
        "sourceFrequency": pl.Int32,
        "sourceAutoAssignedConceptIds": pl.Int32,
        "matchScore": pl.Float32,
        "mappingStatus": pl.String,
        "equivalence": pl.String,
        "statusSetBy": pl.String,
        "statusSetOn": pl.Int64,
        "conceptId": pl.Int64,
        "conceptName": pl.String,
        "domainId": pl.String,
        "mappingType": pl.String,
        "comment": pl.String,
        "createdBy": pl.String,
        "createdOn": pl.Int64,
        "assignedReviewer": pl.String,
        "ADD_INFO:sourceConceptId": pl.Int64,
        "ADD_INFO:sourceConceptClass": pl.String,
        "ADD_INFO:sourceDomain": pl.String,
        "ADD_INFO:sourceValidStartDate": pl.String,
        "ADD_INFO:sourceValidEndDate": pl.String,
        "ADD_INFO:sourceParents": pl.String,
        "ADD_INFO:sourceParentVocabulary": pl.String,
        "ADD_INFO:sourceName_fi": pl.String,
        "ADD_INFO:validationMessages": pl.String,
        "ADD_INFO:autoUpdatingInfo": pl.String,
        "ADD_INFO:auto_concept_id_equivalence": pl.String,
        "ADD_INFO:Valuepercentiles": pl.String,
        "ADD_INFO:omopQuantity": pl.String,
        "ADD_INFO:testNameAbbreviation": pl.String,
        }

def load_mappings(mappings_dir: Path, subdirs: str) -> pl.LazyFrame:
    usagi_csv_paths = mappings_dir / subdirs / "*.usagi.csv"
    return pl.scan_csv(usagi_csv_paths, schema=mapping_schema)

def number_of_mappings(mappings: pl.LazyFrame) -> int:
    return mappings.select("conceptId").collect().shape[0]

def remove_nulls(mappings: pl.LazyFrame) -> pl.LazyFrame:
    return mappings.filter(
            pl.col("sourceName").is_not_null()
            & pl.col("conceptId").is_not_null()
            & pl.col("conceptName").is_not_null()
            )

def clean_exact_matches(mappings: pl.LazyFrame) -> pl.LazyFrame:
    return mappings.filter(
            pl.col("conceptName") != pl.col("sourceName")
            )

def load_concepts(concepts_path: Path) -> pl.LazyFrame:
    return pl.scan_csv(concepts_path, separator="\t", quote_char="")

def match_concept_names(mapped_concepts: pl.LazyFrame) -> pl.LazyFrame:
    return mapped_concepts.filter(pl.col("conceptName").str.to_lowercase() == pl.col("concept_name").str.to_lowercase())

def unmatched_concept_names(mapped_concepts: pl.LazyFrame) -> pl.LazyFrame:
    return mapped_concepts.filter(pl.col("conceptName") != pl.col("concept_name"))

def dump_csv(mapped_concepts: pl.LazyFrame, path: str) -> None:
    mapped_concepts.select(
            pl.col(["sourceName", "conceptId", "conceptName", "concept_name", "domainId",]),
            pl.col("ADD_INFO:sourceName_fi").alias("source_name_finnish")
            ).sink_csv(path)

if __name__ == "__main__":
    mappings = load_mappings(settings.get_mappings_path(), subdirs=settings.mappings_subdirs)
    total_mappings = number_of_mappings(mappings)
    print(f"Total:\t\t\t{total_mappings}")
    non_null = remove_nulls(mappings)
    print(f"Not null:\t\t{number_of_mappings(non_null)}")
    no_exacts = clean_exact_matches(non_null)
    print(f"Not exact matches:\t{number_of_mappings(no_exacts)}")
    concepts = load_concepts(settings.get_concept_path())
    print(f"""
    Mapping to {concepts.collect().shape[0]} OMOP concepts
    ========================================
    """)
    with_concepts = no_exacts.join(
            concepts, left_on="conceptId", right_on="concept_id"
            )
    print(f"With matching concept ID:\t{number_of_mappings(with_concepts)}")
    matched_names = match_concept_names(with_concepts)
    print(f"With matching concept names:\t{number_of_mappings(matched_names)}")
    unmatched_names = unmatched_concept_names(with_concepts)
    print("============\nWriting matched concepts")
    dump_csv(matched_names, settings.output_matched)
    print("============\nWriting unmatched concepts")
    dump_csv(unmatched_names, settings.output_not_matched)
