from rag import suggest

for t in ["මට උදව්වක් ඕන", "අයදුම්පතක් දෙන්න", "මට උදව් එපා", "අද වැස්ස වගේ"]:
    print(t, "->", suggest(t))
