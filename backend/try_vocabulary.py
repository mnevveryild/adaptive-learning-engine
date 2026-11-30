from openai import OpenAI

from app.core.config_loader import load_app_config
from app.core.settings import Settings
from app.services.vocabulary_generator import VocabularyGenerator

settings = Settings()
config = load_app_config()
client = OpenAI(api_key=settings.openai_api_key.get_secret_value())
generator = VocabularyGenerator(client, settings.openai_model)

unit = config.curriculum.units[0]
lesson = generator.generate(unit, config.learner)

print(f"Unit: {unit.title} | Level: {config.learner.level}\n")
for item in lesson.items:
    print(f"{item.word} ({item.part_of_speech}) = {item.turkish_meaning}")
    print(f"   {item.definition}")
    print(f"   e.g. {item.example_sentence}")
    print(f"   note: {item.usage_note}\n")
