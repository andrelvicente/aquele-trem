.PHONY: setup venv dev stop

## Cria o ambiente virtual, instala dependências e sobe os serviços
setup:
	@echo "==> Criando ambiente virtual..."
	python3.12 -m venv .venv
	@echo "==> Instalando dependências..."
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -e ".[dev]"
	@echo "==> Configurando pre-commit..."
	.venv/bin/pre-commit install
	@echo "==> Copiando .env.example para .env (se ainda não existir)..."
	@[ -f .env ] || cp .env.example .env
	@echo "==> Subindo serviços com Docker..."
	docker compose up -d
	@echo "==> Aguardando banco de dados ficar saudável..."
	@until docker compose exec db pg_isready -U $${POSTGRES_USER:-postgres} -d $${POSTGRES_DB:-aquele_trem} > /dev/null 2>&1; do \
		echo "   ...aguardando PostgreSQL..."; \
		sleep 2; \
	done
	@echo "==> Ambiente pronto."

## Cria o venv, instala dependências e configura pre-commit
venv:
	@[ -d .venv ] || python3.12 -m venv .venv
	@echo "==> Atualizando pip..."
	@.venv/bin/pip install --quiet --upgrade pip
	@echo "==> Instalando dependências..."
	@.venv/bin/pip install -e ".[dev]"
	@echo "==> Configurando pre-commit..."
	@.venv/bin/pre-commit install
	@echo ""
	@echo "==> Ambiente virtual pronto. Para ativar, execute:"
	@echo ""
	@echo "    source .venv/bin/activate"
	@echo ""

## Sobe os serviços (ambiente já criado)
dev:
	@echo "==> Subindo serviços com Docker..."
	docker compose up -d
	@echo "==> Serviços no ar."

## Finaliza todos os serviços
stop:
	@echo "==> Encerrando serviços..."
	docker compose down
	@echo "==> Serviços encerrados."
