from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

class Config(BaseSettings):
    model_config: SettingsConfigDict = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8')

    mappings_path: str = "~/FinOMOP_mappings/VOCABULARIES"
    mappings_subdirs: str = "*"
    concept_path: str = "~/vocabs/CONCEPT.csv"

    output_matched: str = "./matched_concepts.csv"
    output_not_matched: str = "./unmatched_concepts.csv"

    def get_mappings_path(self) -> Path:
        return Path(self.mappings_path)

    def get_concept_path(self) -> Path:
        return Path(self.concept_path)
