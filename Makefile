# Backend commands. Run them from the repository root.
# Linux and macOS only; on Windows follow the manual steps in processor/README.md.
# Application settings (APP_*, SMTP_*, ...) live in processor/.env, not here.

SHELL := /usr/bin/env bash

# ========== Registry credentials ==========
# REG_USER and REG_PASS come from the environment, else from the ignored root
# .env file (plain KEY=value lines). Without them, push-service uses an existing
# `docker login` session for the registry.
REG_USER ?= $(shell sed -n 's/^REG_USER=//p' .env 2>/dev/null)
REG_PASS ?= $(shell sed -n 's/^REG_PASS=//p' .env 2>/dev/null)
export REG_USER REG_PASS

# ========== Kubernetes ==========
NAMESPACE_TEST := h-brs-geoinf-test
NAMESPACE_PROD := h-brs-geoinf-prod

REGISTRY := registry.monstrino.com
SERVER_PLATFORM := --platform linux/amd64

SERVICE_NAME := backend
SERVICE_IMAGE_NAME := $(REGISTRY)/geoinformatik/backend
GIT_SHA1 := $(shell git rev-parse --short=10 --verify HEAD)
SERVICE_TAG_IMAGE_NAME := $(SERVICE_IMAGE_NAME):$(GIT_SHA1)

K8S_TEST_FOLDER := k8s/test
K8S_PROD_FOLDER := k8s/prod

# ========== Local development ==========
PYTHON ?= python3
VENV := processor/.venv

.PHONY: local-setup local-run build push-service deploy-backend-test deploy-backend-prod

local-setup:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install -r processor/requirements.txt
	test -f processor/.env || cp processor/.env.example processor/.env

local-run:
	cd processor && .venv/bin/python -m src --reload

# --------------------- Build section --------------------

build:
	DOCKER_BUILDKIT=1 docker build $(SERVER_PLATFORM) -t $(SERVICE_TAG_IMAGE_NAME) processor

push-service: build
	@if [ -n "$$REG_USER" ] && [ -n "$$REG_PASS" ]; then \
		printf '%s' "$$REG_PASS" | docker login $(REGISTRY) -u "$$REG_USER" --password-stdin; \
	else \
		echo "REG_USER/REG_PASS not set: using the existing docker login for $(REGISTRY)"; \
	fi
	docker push $(SERVICE_TAG_IMAGE_NAME)

# --------------------- Deploy section --------------------
# Uses the current kubectl context. The image placeholder in the deployment
# manifest is replaced with this commit's tag before kubectl apply.

deploy-backend-test: push-service
	kubectl apply -f $(K8S_TEST_FOLDER)/00-namespace.yaml
	sed 's|$(SERVICE_IMAGE_NAME):GIT_SHA1|$(SERVICE_TAG_IMAGE_NAME)|' $(K8S_TEST_FOLDER)/$(SERVICE_NAME)/02-deployment.yaml | kubectl apply -n $(NAMESPACE_TEST) -f -
	kubectl apply -n $(NAMESPACE_TEST) -f $(K8S_TEST_FOLDER)/$(SERVICE_NAME)/03-service.yaml
	kubectl rollout status -n $(NAMESPACE_TEST) deployment/$(SERVICE_NAME) --timeout=120s

deploy-backend-prod: push-service
	kubectl apply -f $(K8S_PROD_FOLDER)/00-namespace.yaml
	sed 's|$(SERVICE_IMAGE_NAME):GIT_SHA1|$(SERVICE_TAG_IMAGE_NAME)|' $(K8S_PROD_FOLDER)/$(SERVICE_NAME)/02-deployment.yaml | kubectl apply -n $(NAMESPACE_PROD) -f -
	kubectl apply -n $(NAMESPACE_PROD) -f $(K8S_PROD_FOLDER)/$(SERVICE_NAME)/03-service.yaml
	kubectl rollout status -n $(NAMESPACE_PROD) deployment/$(SERVICE_NAME) --timeout=120s
