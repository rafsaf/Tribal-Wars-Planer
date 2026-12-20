ESBUILD_VERSION=https://registry.npmjs.org/@esbuild/linux-x64/-/linux-x64-0.21.4.tgz
ESBUILD_PATH=./bin/esbuild

ifneq (,$(wildcard ./.env))
    include .env
    export
endif

.PHONY: up
up:
	docker compose up -d postgres_dev
	uv run python manage.py migrate
	DJANGO_SUPERUSER_PASSWORD=admin uv run python manage.py createsuperuser --noinput --username admin --email admin@admin.admin || true
	uv run python manage.py runserver

.PHONY: run
run: up

.PHONY: trans
trans:
	docker compose -f docker-compose.translation.yml run --build --rm trans

bin/esbuild:
	mkdir -p ./bin
	mkdir /tmp/esbuild
	wget -qO- ${ESBUILD_VERSION} | tar xvz -C /tmp/esbuild
	cp /tmp/esbuild/package/bin/esbuild ${ESBUILD_PATH}
	rm -rf /tmp/esbuild

.PHONY: watch
watch: bin/esbuild
	./bin/esbuild --minify --entry-names="[dir]/min.[name]" --watch --outdir=./base/static ./base/static/base.js ./base/static/base.css

.PHONY: to_avif
to_avif:
	# sudo apt install imagemagick
	find base -type f -regex ".*\.\(jpg\|jpeg\|png\)" -exec convert -format avif {}  \; -print
	find base -type f -regex ".*\.\(jpg\|jpeg\|png\)" -exec rm {}  \; -print
	
.PHONY: docs_serve_pl
docs_serve_pl:
	uv run zensical serve -f mkdocs.pl.yml
	
.PHONY: docs_build_pl
docs_build_pl:
	uv run zensical build -f mkdocs.pl.yml

.PHONY: docs_serve_en
docs_serve_en:
	uv run zensical serve -f mkdocs.en.yml

.PHONY: docs_build_en
docs_build_en:
	uv run zensical build -f mkdocs.en.yml

.PHONY: docs_serve_hu
docs_serve_hu:
	uv run zensical serve -f mkdocs.hu.yml

.PHONY: docs_build_hu
docs_build_hu:
	uv run zensical build -f mkdocs.hu.yml

.PHONY: docs_serve_pt-br
docs_serve_pt-br:
	uv run zensical serve -f mkdocs.pt-br.yml

.PHONY: docs_build_pt-br
docs_build_pt-br:
	uv run zensical build -f mkdocs.pt-br.yml

.PHONY: docs_serve_cs
docs_serve_cs:
	uv run zensical serve -f mkdocs.cs.yml

.PHONY: docs_build_cs
docs_build_cs:
	uv run zensical build -f mkdocs.cs.yml

.PHONY: docs_serve_de
docs_serve_de:
	uv run zensical serve -f mkdocs.de.yml

.PHONY: docs_build_de
docs_build_de:
	uv run zensical build -f mkdocs.de.yml

.PHONY: build_cython
build_cython:
	rm utils/write_noble_target.c* || true
	rm utils/write_ram_target.c* || true
	uv run python setup.py build_ext --inplace

.PHONY: test
test:
	uv run pytest -vv --cov --cov-report xml --cov-report term-missing -n auto 

.PHONY: benchmark
benchmark:
	uv run pytest --codspeed

.PHONY: debug_available_troops
debug_available_troops:
	uv run python -m cProfile -o debug_available_troops.prof manage.py debug_available_troops 3
	uv run snakeviz debug_available_troops.prof

.PHONY: altcha_update
altcha_update:
	# make altcha_update [ALTCHA_VERSION=x.y.z], defaults to latest
	./scripts/altcha_update.sh $(ALTCHA_VERSION)

.PHONY: privacy_policy
privacy_policy:
	# make privacy_policy DATE=20-12-2026
	$(if $(DATE),,$(error DATE is required, e.g. make privacy_policy DATE=20-12-2026))
	for lang in pl en; do \
		docker run --rm -v $(CURDIR)/base/static:/data:ro --entrypoint sh pandoc/extra:3.6 -c \
			"pandoc privacy-policy-$$lang-$(DATE).md -o /tmp/out.pdf --pdf-engine=xelatex -V geometry:margin=2cm && cat /tmp/out.pdf" \
			> base/static/privacy-policy-$$lang-$(DATE).pdf \
			|| { rm -f base/static/privacy-policy-$$lang-$(DATE).pdf; exit 1; }; \
	done

.PHONY: stripe_listen
stripe_listen:
	stripe listen --forward-to http://localhost:8000/api/stripe-webhook/

