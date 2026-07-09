"""Unified error codes for the poster pipeline."""

from enum import Enum


class ErrorCode(str, Enum):
    # General
    INTERNAL_ERROR = "INTERNAL_ERROR"
    INVALID_INPUT = "INVALID_INPUT"
    TIMEOUT = "TIMEOUT"

    # Novel understanding
    TEXT_TOO_SHORT = "TEXT_TOO_SHORT"
    NO_PROTAGONIST_FOUND = "NO_PROTAGONIST_FOUND"
    FACT_EXTRACTION_FAILED = "FACT_EXTRACTION_FAILED"
    STRATEGY_FAILED = "STRATEGY_FAILED"

    # Visual / Prompts
    UNKNOWN_TEMPLATE = "UNKNOWN_TEMPLATE"
    VISUAL_PLAN_FAILED = "VISUAL_PLAN_FAILED"
    PROMPT_COMPILE_FAILED = "PROMPT_COMPILE_FAILED"

    # Generation
    COMFYUI_UNAVAILABLE = "COMFYUI_UNAVAILABLE"
    COMFYUI_TIMEOUT = "COMFYUI_TIMEOUT"
    GENERATION_FAILED = "GENERATION_FAILED"
    NO_CANDIDATES = "NO_CANDIDATES"

    # Ranking
    RANKING_FAILED = "RANKING_FAILED"
    ALL_REJECTED = "ALL_REJECTED"

    # Typography
    TYPOGRAPHY_FAILED = "TYPOGRAPHY_FAILED"
    FONT_NOT_FOUND = "FONT_NOT_FOUND"
    TITLE_OVERFLOW = "TITLE_OVERFLOW"
    FINAL_QC_FAILED = "FINAL_QC_FAILED"

    # Export
    EXPORT_FAILED = "EXPORT_FAILED"

    # Jobs
    JOB_NOT_FOUND = "JOB_NOT_FOUND"
    JOB_ALREADY_RUNNING = "JOB_ALREADY_RUNNING"


ERROR_MESSAGES = {
    ErrorCode.INTERNAL_ERROR: "Internal server error",
    ErrorCode.INVALID_INPUT: "Invalid input data",
    ErrorCode.TIMEOUT: "Request timed out",
    ErrorCode.TEXT_TOO_SHORT: "Novel text too short for analysis",
    ErrorCode.NO_PROTAGONIST_FOUND: "Could not identify protagonist",
    ErrorCode.FACT_EXTRACTION_FAILED: "Fact extraction failed",
    ErrorCode.STRATEGY_FAILED: "Cover strategy determination failed",
    ErrorCode.UNKNOWN_TEMPLATE: "Unknown visual template",
    ErrorCode.VISUAL_PLAN_FAILED: "Visual plan generation failed",
    ErrorCode.PROMPT_COMPILE_FAILED: "Prompt compilation failed",
    ErrorCode.COMFYUI_UNAVAILABLE: "ComfyUI service unavailable",
    ErrorCode.COMFYUI_TIMEOUT: "ComfyUI generation timed out",
    ErrorCode.GENERATION_FAILED: "Image generation failed",
    ErrorCode.NO_CANDIDATES: "No valid image candidates generated",
    ErrorCode.RANKING_FAILED: "Image ranking failed",
    ErrorCode.ALL_REJECTED: "All candidates rejected by QC",
    ErrorCode.TYPOGRAPHY_FAILED: "Typography rendering failed",
    ErrorCode.FONT_NOT_FOUND: "Required font not found",
    ErrorCode.TITLE_OVERFLOW: "Title text exceeds safe area",
    ErrorCode.FINAL_QC_FAILED: "Final quality check failed",
    ErrorCode.EXPORT_FAILED: "Export failed",
    ErrorCode.JOB_NOT_FOUND: "Job not found",
    ErrorCode.JOB_ALREADY_RUNNING: "Job is already running",
}
