from pypdf import PdfReader

from app.core.paths import GRAMMAR_BOOK_PATH

reader = PdfReader(GRAMMAR_BOOK_PATH)
pages = [page.extract_text() or "" for page in reader.pages]

print(f"Pages:      {len(pages)}")
print(f"Characters: {sum(len(text) for text in pages)}")
empty_pages = [number for number, text in enumerate(pages, start=1) if len(text.strip()) < 50]
print(f"Nearly empty pages ({len(empty_pages)}): {empty_pages[:20]}")


def print_outline(items: list, depth: int = 0) -> None:
    for item in items:
        if isinstance(item, list):
            print_outline(item, depth + 1)
        else:
            page = reader.get_destination_page_number(item) + 1
            print(f"{'  ' * depth}{item.title}  (page {page})")


print("\n===== OUTLINE (table of contents) =====")
if reader.outline:
    print_outline(reader.outline)
else:
    print("This PDF has no outline.")

for number in (10, 50, 100):
    if number <= len(pages):
        print(f"\n===== PAGE {number} =====")
        print(pages[number - 1][:1500])