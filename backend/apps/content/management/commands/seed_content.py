"""Popula o catálogo com dados brasileiros para desenvolvimento.

Uso:
    docker compose exec web python manage.py seed_content
    docker compose exec web python manage.py seed_content --reset

Mídia (fotos e stems) é gerada como placeholder — substituir via admin
quando tiver arquivos reais.
"""
from __future__ import annotations

import io
import random
import unicodedata

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from apps.content.models import Difficulty, MapLocation, MusicTrack, PhotoQuestion, QuizQuestion


# ---------------------------------------------------------------------------
# Dados — texto 100% real, mídia gerada como placeholder.
# ---------------------------------------------------------------------------

QUIZ = [
    {
        "text": "Qual rio corta a cidade de São Paulo?",
        "correct": "Tietê",
        "wrong": ["Pinheiros", "Tamanduateí", "Paraíba do Sul"],
        "category": "Geografia",
        "difficulty": Difficulty.EASY,
    },
    {
        "text": "Em que ano foi proclamada a República no Brasil?",
        "correct": "1889",
        "wrong": ["1822", "1888", "1891"],
        "category": "História",
        "difficulty": Difficulty.MEDIUM,
    },
    {
        "text": "Qual é o maior estado brasileiro em área?",
        "correct": "Amazonas",
        "wrong": ["Pará", "Mato Grosso", "Minas Gerais"],
        "category": "Geografia",
        "difficulty": Difficulty.EASY,
    },
    {
        "text": "Quem escreveu 'Memórias Póstumas de Brás Cubas'?",
        "correct": "Machado de Assis",
        "wrong": ["José de Alencar", "Aluísio Azevedo", "Lima Barreto"],
        "category": "Literatura",
        "difficulty": Difficulty.MEDIUM,
    },
    {
        "text": "Qual cidade sediou a final da Copa do Mundo de 2014?",
        "correct": "Rio de Janeiro",
        "wrong": ["São Paulo", "Brasília", "Belo Horizonte"],
        "category": "Esportes",
        "difficulty": Difficulty.EASY,
    },
    {
        "text": "Qual jogador é conhecido como 'Rei do Futebol'?",
        "correct": "Pelé",
        "wrong": ["Zico", "Garrincha", "Ronaldo"],
        "category": "Esportes",
        "difficulty": Difficulty.EASY,
    },
    {
        "text": "Qual é a capital do estado do Acre?",
        "correct": "Rio Branco",
        "wrong": ["Macapá", "Boa Vista", "Porto Velho"],
        "category": "Geografia",
        "difficulty": Difficulty.HARD,
    },
    {
        "text": "Em que ano os portugueses chegaram ao Brasil?",
        "correct": "1500",
        "wrong": ["1492", "1499", "1502"],
        "category": "História",
        "difficulty": Difficulty.EASY,
    },
    {
        "text": "Qual é o maior bioma brasileiro?",
        "correct": "Amazônia",
        "wrong": ["Cerrado", "Mata Atlântica", "Pantanal"],
        "category": "Geografia",
        "difficulty": Difficulty.EASY,
    },
    {
        "text": "Quem dirigiu o filme 'Cidade de Deus' (2002)?",
        "correct": "Fernando Meirelles",
        "wrong": ["Walter Salles", "José Padilha", "Bruno Barreto"],
        "category": "Cinema",
        "difficulty": Difficulty.HARD,
    },
    {
        "text": "Qual cantora gravou 'Show das Poderosas'?",
        "correct": "Anitta",
        "wrong": ["Ludmilla", "Pabllo Vittar", "Iza"],
        "category": "Música",
        "difficulty": Difficulty.EASY,
    },
    {
        "text": "Qual é a unidade monetária do Brasil desde 1994?",
        "correct": "Real",
        "wrong": ["Cruzeiro", "Cruzado", "Cruzeiro Real"],
        "category": "História",
        "difficulty": Difficulty.MEDIUM,
    },
]

MAP_LOCATIONS = [
    {"name": "Cristo Redentor — Rio de Janeiro", "lat": -22.9519, "lng": -43.2105, "diff": Difficulty.EASY},
    {"name": "Pão de Açúcar — Rio de Janeiro", "lat": -22.9486, "lng": -43.1572, "diff": Difficulty.EASY},
    {"name": "Cataratas do Iguaçu — Foz do Iguaçu", "lat": -25.6953, "lng": -54.4367, "diff": Difficulty.MEDIUM},
    {"name": "Pelourinho — Salvador", "lat": -12.9714, "lng": -38.5106, "diff": Difficulty.MEDIUM},
    {"name": "Lençóis Maranhenses — Barreirinhas", "lat": -2.4855, "lng": -43.1259, "diff": Difficulty.HARD},
    {"name": "Teatro Amazonas — Manaus", "lat": -3.1306, "lng": -60.0231, "diff": Difficulty.MEDIUM},
    {"name": "Congresso Nacional — Brasília", "lat": -15.7998, "lng": -47.8645, "diff": Difficulty.EASY},
    {"name": "Pampulha — Belo Horizonte", "lat": -19.8517, "lng": -43.9785, "diff": Difficulty.HARD},
]

PHOTO_FAMOSOS = [
    {"name": "Anitta", "category": "Música"},
    {"name": "Pelé", "category": "Esportes"},
    {"name": "Xuxa Meneghel", "category": "TV"},
    {"name": "Neymar Jr.", "category": "Esportes"},
    {"name": "Caetano Veloso", "category": "Música"},
    {"name": "Roberto Carlos", "category": "Música"},
    {"name": "Silvio Santos", "category": "TV"},
    {"name": "Ayrton Senna", "category": "Esportes"},
]
# Distratores de cada categoria (para preencher wrong_options)
PHOTO_WRONGS = {
    "Música": ["Ivete Sangalo", "Luan Santana", "Marília Mendonça", "Gilberto Gil", "Pabllo Vittar"],
    "Esportes": ["Ronaldinho", "Gabriel Medina", "Rebeca Andrade", "Zico", "Marta"],
    "TV": ["Faustão", "Ana Maria Braga", "Luciano Huck", "Galvão Bueno", "Hebe Camargo"],
}

MUSICAS = [
    {"title": "Garota de Ipanema", "artist": "Tom Jobim & Vinicius de Moraes", "genre": "Bossa Nova"},
    {"title": "Evidências", "artist": "Chitãozinho & Xororó", "genre": "Sertanejo"},
    {"title": "Show das Poderosas", "artist": "Anitta", "genre": "Pop"},
    {"title": "Aquarela do Brasil", "artist": "Ary Barroso", "genre": "Samba"},
    {"title": "Tocando em Frente", "artist": "Almir Sater", "genre": "MPB"},
    {"title": "O Mundo é um Moinho", "artist": "Cartola", "genre": "Samba"},
]
MUSIC_WRONGS = [
    "Águas de Março", "Trem das Onze", "Maria, Maria", "Sina", "Tigresa",
    "Asa Branca", "Faroeste Caboclo", "Romaria", "Lanterna dos Afogados",
    "Detalhes", "Como Nossos Pais", "É Preciso Saber Viver",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _slug(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "".join(c if c.isalnum() else "_" for c in norm).strip("_").lower()


def _placeholder_image(label: str, size=(1024, 768)) -> ContentFile:
    """Gera um JPEG colorido com o texto centralizado."""
    rng = random.Random(label)
    bg = (rng.randint(40, 180), rng.randint(40, 180), rng.randint(40, 180))
    img = Image.new("RGB", size, bg)
    draw = ImageDraw.Draw(img)

    # Tenta uma fonte TTF razoável; se não houver, cai pro default (pequeno).
    font = None
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        try:
            font = ImageFont.truetype(path, 60)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), label, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    pos = ((size[0] - w) // 2, (size[1] - h) // 2)
    # Sombra
    draw.text((pos[0] + 3, pos[1] + 3), label, fill=(0, 0, 0), font=font)
    draw.text(pos, label, fill=(255, 255, 255), font=font)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    buf.seek(0)
    return ContentFile(buf.getvalue(), name=f"{_slug(label)}.jpg")


def _placeholder_audio(label: str) -> ContentFile:
    """Stem placeholder — arquivo .mp3 vazio (substituir via admin com Demucs)."""
    return ContentFile(b"", name=f"{_slug(label)}.mp3")


def _pick_wrongs(pool: list[str], correct: str, n: int = 3) -> list[str]:
    options = [x for x in pool if x.lower() != correct.lower()]
    random.shuffle(options)
    return options[:n]


# ---------------------------------------------------------------------------
# Command
# ---------------------------------------------------------------------------

class Command(BaseCommand):
    help = "Popula o banco com conteúdo brasileiro de exemplo (placeholders para mídia)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Apaga todo o conteúdo existente antes de popular.",
        )

    def handle(self, *args, **opts):
        if opts["reset"]:
            self.stdout.write(self.style.WARNING("Apagando conteúdo existente…"))
            QuizQuestion.objects.all().delete()
            MapLocation.objects.all().delete()
            PhotoQuestion.objects.all().delete()
            MusicTrack.objects.all().delete()

        self._seed_quiz()
        self._seed_map()
        self._seed_photo()
        self._seed_music()

        self.stdout.write(self.style.SUCCESS("\nSeed concluído."))
        self.stdout.write(
            f"  Quiz:  {QuizQuestion.objects.count()}\n"
            f"  Mapa:  {MapLocation.objects.count()}\n"
            f"  Foto:  {PhotoQuestion.objects.count()}\n"
            f"  Música: {MusicTrack.objects.count()}"
        )

    def _seed_quiz(self):
        created = 0
        for q in QUIZ:
            if QuizQuestion.objects.filter(text=q["text"]).exists():
                continue
            QuizQuestion.objects.create(
                text=q["text"],
                correct=q["correct"],
                wrong_options=q["wrong"],
                category=q["category"],
                difficulty=q["difficulty"],
            )
            created += 1
        self.stdout.write(f"Quiz: {created} novas perguntas.")

    def _seed_map(self):
        created = 0
        for loc in MAP_LOCATIONS:
            if MapLocation.objects.filter(location_name=loc["name"]).exists():
                continue
            obj = MapLocation(
                lat=loc["lat"],
                lng=loc["lng"],
                location_name=loc["name"],
                difficulty=loc["diff"],
            )
            obj.photo.save(f"{_slug(loc['name'])}.jpg", _placeholder_image(loc["name"]), save=False)
            obj.save()
            created += 1
        self.stdout.write(f"Mapa: {created} novos locais.")

    def _seed_photo(self):
        created = 0
        for famoso in PHOTO_FAMOSOS:
            if PhotoQuestion.objects.filter(title=famoso["name"]).exists():
                continue
            wrongs = _pick_wrongs(PHOTO_WRONGS[famoso["category"]], famoso["name"])
            obj = PhotoQuestion(
                title=famoso["name"],
                category=famoso["category"],
                wrong_options=wrongs,
            )
            obj.image.save(f"{_slug(famoso['name'])}.jpg", _placeholder_image(famoso["name"]), save=False)
            obj.save()
            created += 1
        self.stdout.write(f"Foto: {created} novos famosos.")

    def _seed_music(self):
        created = 0
        for m in MUSICAS:
            if MusicTrack.objects.filter(title=m["title"], artist=m["artist"]).exists():
                continue
            wrongs = _pick_wrongs(MUSIC_WRONGS, m["title"])
            obj = MusicTrack(
                title=m["title"],
                artist=m["artist"],
                genre=m["genre"],
                wrong_options=wrongs,
            )
            slug = _slug(m["title"])
            obj.stem_drums.save(f"{slug}_drums.mp3", _placeholder_audio(f"{slug}_drums"), save=False)
            obj.stem_bass.save(f"{slug}_bass.mp3", _placeholder_audio(f"{slug}_bass"), save=False)
            obj.stem_other.save(f"{slug}_other.mp3", _placeholder_audio(f"{slug}_other"), save=False)
            obj.stem_full.save(f"{slug}_full.mp3", _placeholder_audio(f"{slug}_full"), save=False)
            obj.cover.save(f"{slug}_cover.jpg", _placeholder_image(f"{m['title']}\n{m['artist']}", size=(800, 800)), save=False)
            obj.save()
            created += 1
        self.stdout.write(f"Música: {created} novas músicas.")
