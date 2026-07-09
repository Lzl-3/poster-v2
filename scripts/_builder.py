#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2E verify script"""
import sys, os, json, time, re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.contracts.schemas import TextPackage
from src.novel.text_cleaner import TextCleaner
from src.novel.fact_extractor import FactExtractor
from src.strategy.cover_strategy import CoverStrategist
from src.visual.template_registry import TemplateRegistry
from src.visual.visual_director import VisualDirector
from src.prompts.prompt_compiler import PromptCompiler
from src.generation.comfy_client import ComfyUIClient
from src.generation.workflow_builder import WorkflowBuilder
from src.generation.batch_generator import BatchGenerator
from src.ranking.image_ranker import ImageRanker
from src.typography.layout_engine import LayoutEngine
from src.typography.renderer import TypographyRenderer
from src.export.exporter import Exporter
from src.export.final_qc import FinalQC
from src.config.settings import settings
