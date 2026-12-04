"""
Data processing utilities for translation pipeline, includes parsing, language detection, extraction, and utility functions.
"""

import re
import ast
import pandas as pd
from transformers import AutoTokenizer
from scripts.candidate_generation.response_parsing import parse_model_response
from scripts.candidate_generation.response_schemas import CandidateResponse

# Backward-compatible name for modules that imported the former schema directly.
TranslationResponse = CandidateResponse

class TranslationRefusedError(ValueError):
	"""Raised when the model explicitly returns null for translated_term (e.g. undeciphered scripts)."""
	def __init__(self, rationale: str):
		super().__init__(rationale)
		self.rationale = rationale

def parse_translation_response(message_content: str | None) -> TranslationResponse:
	"""
	Validate a production candidate response through the shared Pydantic parser.

	Exact candidate JSON passes strict validation. Historical translated-field keys,
	markdown fences, and Python-style dictionaries may be recovered by the shared
	salvage pass. Existing callers continue to receive the historical translated_term
	and translation_rationale properties while new output uses candidate field names.
	"""
	parsed = parse_model_response(message_content, "candidate_generation")
	if parsed.parse_status == "parse_failure":
		raise ValueError(parsed.parse_error or "Could not parse candidate response")
	response = CandidateResponse(
		candidate_term=parsed.candidate_term,
		candidate_rationale=parsed.candidate_rationale,
	)
	response._parse_status = parsed.parse_status
	return response

def check_detect_language(row: pd.Series, is_repo: bool = False, console=None, translate_client=None) -> pd.Series:
	"""
	Checks the detected language of a row of text using Google Cloud Translate API

	Parameters
	----------
	row : pd.Series
		A row of a dataframe with a text column
	is_repo : bool
		A boolean indicating whether the text is a repo description or a bio
	console : Console
		Rich console for logging output
	translate_client : google.cloud.translate_v2.Client
		Google Translate client

	Returns a series with the detected language and confidence score
	"""
	text = row.description if is_repo else row.bio
	if pd.notna(text) and len(text) > 1:  # Additional check if text is not NaN
		try:
			result = translate_client.detect_language(text)
			row['detected_language'] = result['language']
			row['detected_language_confidence'] = result['confidence']
		except Exception as e:
			if console:
				console.print(f"Error detecting language for {text}: {e}", style="bold red")
			row['detected_language'] = None
			row['detected_language_confidence'] = None
	else:
		row['detected_language'] = None
		row['detected_language_confidence'] = None
	return row

def extract_dictionaries_from_string(text: str) -> list:
	"""
	Extract dictionaries from a string.

	Parameters
	----------
	text : str
		The input string containing dictionary-like patterns.

	Returns
	-------
	list
		A list of extracted dictionaries.
	"""
	if pd.isna(text):
		return []

	# Find all dictionary-like patterns in the string
	pattern = r"\{.*?\}"
	matches = re.findall(pattern, text)

	# Parse the found patterns into dictionaries
	dictionaries = []
	for match in matches:
		try:
			dictionaries.append(ast.literal_eval(match))
		except (ValueError, SyntaxError):
			continue

	return dictionaries

def extract_ollama_translated_term(row: pd.Series, col_prefix: str = 'ollama') -> pd.Series:
	"""
	Extract the translated term from the Ollama extracted dictionaries.

	Parameters
	----------
	row : pd.Series
		A row of the DataFrame.
	col_prefix : str
		Column prefix for the model (e.g. 'llama', 'gemma', 'qwen', 'mistral').
	"""
	extracted_col = f'{col_prefix}_extracted_dictionaries'
	translation_col = f'{col_prefix}_translation'
	translation = None
	for dictionary in row[extracted_col]:
		if 'candidate_term' in dictionary:
			translation = dictionary['candidate_term']
		elif 'translated_term' in dictionary:
			translation = dictionary['translated_term']
	row[translation_col] = translation
	return row


def is_enmt_model_available(target_lang: str, console=None) -> bool:
	"""
	Function to check if a model is available for a target language in EasyNMT

	Parameters
	----------
	target_lang : str
		A target language code
	console : Console
		Rich console for logging output

	Returns a boolean indicating whether the model is available
	"""
	model_name = f"Helsinki-NLP/opus-mt-en-{target_lang}"
	try:
		# Attempt to load the model tokenizer to check availability
		_ = AutoTokenizer.from_pretrained(model_name)
		return True
	except Exception as e:
		if console:
			console.print(f"Model not available for {target_lang}: {e}", style="bold red")
		return False
