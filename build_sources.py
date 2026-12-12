"""소스 이미지를 base64로 묶어 sources.js 로 만든다.
이미지를 추가/교체한 뒤 `python build_sources.py` 를 다시 실행하면 된다.
(index.html 을 더블클릭으로 열어도 저장 버튼이 동작하도록 data URL 로 임베드)"""
import base64, json, mimetypes, pathlib

HERE = pathlib.Path(__file__).parent
FILES = {
    "homo": "호모사피엔스.png",
    "animal": "동물.png",
    "female": "암컷.jpg",
}

out = {}
for key, name in FILES.items():
    p = HERE / name
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    out[key] = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()

(HERE / "sources.js").write_text(
    "window.SOURCE_IMAGES = " + json.dumps(out) + ";\n", encoding="utf-8"
)
print("sources.js written:", ", ".join(out))
