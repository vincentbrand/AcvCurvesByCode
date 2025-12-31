SHELL := /bin/bash
CURVES_DIR := curves

.PHONY: run
run:
	@printf "\n"; \
	printf "\n" ; \
	printf '%s\n' " ░▒▓██████▓▒░░▒▓█▓▒░░▒▓█▓▒░▒▓███████▓▒░░▒▓█▓▒░░▒▓█▓▒░▒▓████████▓▒░"; \
	printf '%s\n' "░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░"; \
	printf '%s\n' "░▒▓█▓▒░      ░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░░▒▓█▓▒▒▓█▓▒░░▒▓█▓▒░"; \
	printf '%s\n' "░▒▓█▓▒░      ░▒▓█▓▒░░▒▓█▓▒░▒▓███████▓▒░ ░▒▓█▓▒▒▓█▓▒░░▒▓██████▓▒░"; \
	printf '%s\n' "░▒▓█▓▒░      ░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░ ░▒▓█▓▓█▓▒░ ░▒▓█▓▒░"; \
	printf '%s\n' "░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░▒▓█▓▒░░▒▓█▓▒░ ░▒▓█▓▓█▓▒░ ░▒▓█▓▒░"; \
	printf '%s\n' " ░▒▓██████▓▒░ ░▒▓██████▓▒░░▒▓█▓▒░░▒▓█▓▒░  ░▒▓██▓▒░  ░▒▓████████▓▒░"; \
	printf "\n" ; \
	set -euo pipefail; \
	printf '%s\n' 'created by Vincent Brand'; \
	printf "\n" ; \
	printf "\n" ; \
	files=($(CURVES_DIR)/*.acv); \
	if [ $${#files[@]} -eq 0 ]; then \
		echo "No .acv files found in $(CURVES_DIR)"; \
		exit 1; \
	fi; \
	echo "Select a curves file:"; \
	select f in "$${files[@]}"; do \
		if [ -n "$$f" ]; then \
			echo "Using $$f"; \
			docker compose run --rm acv-curves \
				--input /input \
				--output /output \
				--curves "/curves/$$(basename "$$f")" \
				--overwrite; \
			break; \
		else \
			echo "Invalid selection"; \
		fi; \
	done
