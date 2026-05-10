# Quiz Party — Backend

Backend Django para o app **Quiz Party** (Flutter + party games multiplayer).
Substitui a stack original Firebase por Django + Postgres + Redis + MinIO, tudo
local via Docker.

## Stack

| Camada | Tecnologia |
| --- | --- |
| App | Django 5 + DRF |
| Tempo real | Django Channels (WebSocket) + Redis |
| Banco | PostgreSQL 16 |
| Storage | MinIO (S3-compatível) |
| Auth | JWT anônimo (SimpleJWT) |
| Server | Daphne (ASGI) |

## Subir o ambiente

```powershell
# 1. Da raiz do repo, copie o .env (só na primeira vez)
Copy-Item .env.example .env

# 2. Suba tudo
docker compose up --build
```

Pronto. O entrypoint do container `web` faz tudo automaticamente em ordem:

1. `makemigrations accounts content rooms games --noinput`
2. `migrate --noinput`
3. `ensure_superuser` (cria `admin/admin` do `.env` se não existir)
4. `seed_content` (popula catálogo BR — idempotente)
5. `daphne` em `0.0.0.0:8000`

Quando o log mostrar **"Listening on TCP address 0.0.0.0:8000"**, abre:

- http://localhost:8000/admin/ — login `admin`/`admin` (do `.env`)
- http://localhost:9001/ — console MinIO (`minioadmin`/`minioadmin`)

> O `seed_content` cria 12 perguntas de quiz, 8 locais BR no mapa, 8 famosos e
> 6 músicas. **Mídia é placeholder** (fotos PIL coloridas com nome, stems mp3
> vazios). Substitua pelas mídias reais no admin quando tiver.

### Resetar tudo

```powershell
docker compose down -v        # apaga volumes (postgres + minio)
docker compose up --build     # sobe limpo, recriando schema e seed
```

### Re-seedar sem derrubar nada

```powershell
docker compose exec web python manage.py seed_content --reset
```

Endpoints de interesse:

| URL | Descrição |
| --- | --- |
| http://localhost:8000/admin/ | Django Admin (cadastro de conteúdo) |
| http://localhost:9001/ | Console MinIO (login `minioadmin`/`minioadmin`) |
| http://localhost:9000/quizparty-media/... | URLs públicas de mídia |
| http://localhost:8000/api/... | API REST |
| ws://localhost:8000/ws/rooms/{code}/?token=... | WebSocket da sala |

## Fluxo de teste manual

```powershell
# 1. Gerar token anônimo
$auth = Invoke-RestMethod -Method Post http://localhost:8000/api/auth/anonymous/
$token = $auth.access
$headers = @{ Authorization = "Bearer $token" }

# 2. Criar sala (precisa ter conteúdo cadastrado para o game_type escolhido)
$room = Invoke-RestMethod -Method Post http://localhost:8000/api/rooms/ `
  -Headers $headers `
  -ContentType "application/json" `
  -Body (@{ game_type = "quiz"; name = "Host" } | ConvertTo-Json)
$code = $room.code

# 3. Em outra sessão (outro token), entrar na sala
$auth2 = Invoke-RestMethod -Method Post http://localhost:8000/api/auth/anonymous/
$h2 = @{ Authorization = "Bearer $($auth2.access)" }
Invoke-RestMethod -Method Post "http://localhost:8000/api/rooms/$code/join/" `
  -Headers $h2 -ContentType "application/json" `
  -Body (@{ name = "Player 2" } | ConvertTo-Json)

# 4. Host inicia
Invoke-RestMethod -Method Post "http://localhost:8000/api/rooms/$code/start/" -Headers $headers

# 5. Player responde a rodada 0
Invoke-RestMethod -Method Post "http://localhost:8000/api/rooms/$code/answer/" `
  -Headers $h2 -ContentType "application/json" `
  -Body (@{ round_index = 0; answered_index = 1; elapsed_secs = 4 } | ConvertTo-Json)

# 6. Host avança (question -> reveal -> question -> ... -> finished)
Invoke-RestMethod -Method Post "http://localhost:8000/api/rooms/$code/advance/" -Headers $headers
```

WebSocket (com `wscat`):

```bash
wscat -c "ws://localhost:8000/ws/rooms/ABC123/?token=<jwt>"
```

A cada chamada REST que altera o estado da sala, todos os clientes conectados
ao WS recebem `{"type": "room.update", "payload": {...sala completa...}}`.

## Estrutura de apps

```
apps/
├── accounts/   # auth anônima + middleware JWT do WebSocket
├── content/    # catálogo cadastrado pelo admin (4 tipos)
├── rooms/      # Room/Player/Answer + REST + WebSocket consumer
└── games/      # funções puras de pontuação dos 4 minigames
```

A regra de pontuação dos 4 minigames mora em `apps/games/scoring.py` —
balanceamento muda lá e em lugar nenhum mais. Testes em `apps/games/tests.py`
cobrem os exemplos do design doc.

## Rodar testes

```powershell
docker compose exec web python manage.py test
```

## Game types disponíveis

- `photo` — Foto Misteriosa (6 rodadas, 20s, faseado por blur)
- `quiz`  — Quiz Geral (6 rodadas, 20s, score por velocidade)
- `map`   — Onde no Mapa? (5 rodadas, 30s, score por distância haversine)
- `music` — Adivinhe a Música (6 rodadas, 32s, faseado por stems)

Cada partida faz **snapshot** do conteúdo no momento da criação da sala
(`Room.questions` é JSONField). Editar o catálogo no admin durante uma partida
ativa não afeta a partida em curso.
