import argparse
from datetime import datetime
from sqlmodel import Session
from src.pipeline.pipeline import MachineLearningPipeline
from src.data.generator import SyntheticClinicalGenerator
from src.data.loader import EDWDatabaseConnector
from src.features.matrix_builder import TransitionMatrixBuilder
from src.features.selectors import ClinicalFeatureSelector
from src.state.cohort_machine import CohortStateMachine
from src.models.trainer import ModelTrainer
from src.models.schemas import PatientDimension, EncounterDimension, ModelTrainingInput

__all__ = ["Pipeline"]
