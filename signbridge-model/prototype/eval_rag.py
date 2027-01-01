"""RAG accuracy. NONE = gelapena wakyayak nathi ewa."""
from rag import retrieve, llm_pick

TESTS = [
    ("මට පොඩි උදව්වක් කරන්න පුළුවන්ද", "HELP"),
    ("මට සහාය ඕන", "HELP"),
    ("ඉල්ලුම් පත්‍රයක් දෙන්න", "FORM"),
    ("මට අයදුම් කරන්න කොළයක් ඕන", "FORM"),
    ("විනාඩියක් බලාගෙන ඉන්න", "WAIT"),
    ("පොඩ්ඩක් රැඳෙන්න", "WAIT"),
    ("හෙට දවසේ ආපහු එන්න", "TOMORROW"),
    ("අනිද්දා නෙවෙයි හෙට එන්න", "TOMORROW"),
    ("හැඳුනුම්පත දෙන්නකෝ", "ID"),
    ("ඔයාගේ අයිඩී කාඩ් එක පෙන්නන්න", "ID"),
    ("මේ තැන අත්සන් කරන්න", "SIGN"),
    ("පහළින් ඔබේ අත්සන යොදන්න", "SIGN"),
    ("හෙට එන්න එපා", "NONE"),
    ("අත්සන් කරන්න එපා", "NONE"),
    ("අද කාර්යාලය වසා ඇත", "NONE"),
    ("ගාස්තුව රුපියල් පන්සියයයි", "NONE"),
]

top1 = top3 = final = llm_used = 0
positives = sum(want != "NONE" for _, want in TESTS)
for text, want in TESTS:
    found = retrieve(text)
    pick = llm_pick(text, found)
    top1 += found[0] == want
    top3 += want in found
    if pick is not None:
        llm_used += 1
        final += pick == want
    print(f"{text} | expected={want} retrieval={found[0]} llm={pick}")

print(f"\nRetrieval top-1: {top1}/{positives}")
print(f"Retrieval top-3: {top3}/{positives}")
if llm_used == len(TESTS):
    print(f"RAG (LLM) accuracy: {final}/{len(TESTS)}")
else:
    print(f"LLM eka hama test ekatama wada kale naha ({llm_used}/{len(TESTS)}). API key balanna.")
