from typing import Literal

from pydantic import BaseModel, Field

PartOfSpeech = Literal["noun", "verb", "adjective", "adverb", "phrase"]


class WordChoice(BaseModel):
    word: str = Field(description="The English word or short phrase, in its base form")
    part_of_speech: PartOfSpeech


class WordSelection(BaseModel):
    words: list[WordChoice]


class VocabularyItem(BaseModel):
    word: str = Field(description="Exactly the word you were given")
    part_of_speech: PartOfSpeech
    definition: str = Field(description="A simple English definition")
    turkish_meaning: str = Field(description="The Turkish meaning that matches the example")
    example_sentence: str = Field(description="A natural English sentence using the word")
    usage_note: str = Field(description="When or where the word is typically used")
    quiz_sentence: str = Field(
        description="A different sentence that contains the word exactly as given"
    )


class VocabularyLesson(BaseModel):
    items: list[VocabularyItem]
