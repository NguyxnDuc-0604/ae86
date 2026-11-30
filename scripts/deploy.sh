#!/usr/bin/env bash
set -euo pipefail

deploy_path=${1:?Expected deployment directory}
export REGISTRY_OWNER=${2:?Expected registry owner}
export IMAGE_TAG=${3:?Expected immutable image tag}
[[ "$REGISTRY_OWNER" =~ ^[a-z0-9][a-z0-9-]*$ ]] || { echo 'Invalid registry owner' >&2; exit 1; }
[[ "$IMAGE_TAG" =~ ^sha-[0-9a-f]{40}$ ]] || { echo 'Invalid image tag' >&2; exit 1; }
cd "$deploy_path"

if [[ ! -f .env.production ]]; then
  echo 'Missing .env.production. Create it from .env.production.example before enabling deployment.' >&2
  exit 1
fi

compose=(docker compose --project-name war-remnants-voice --env-file .env.production -f docker-compose.prod.yml)
"${compose[@]}" config --quiet

previous_tag=''
if [[ -f .deployed-image-tag ]]; then
  previous_tag=$(cat .deployed-image-tag)
  [[ "$previous_tag" =~ ^sha-[0-9a-f]{40}$ ]] || { echo 'Invalid previous image tag' >&2; exit 1; }
fi

# Pull before changing the running application. A failed build/pull requires no rollback.
"${compose[@]}" pull
if "${compose[@]}" up -d --wait --wait-timeout 180; then
  printf '%s\n' "$IMAGE_TAG" > .deployed-image-tag
  echo "Deployment healthy: $IMAGE_TAG"
else
  echo "Deployment failed: $IMAGE_TAG" >&2
  "${compose[@]}" ps
  if [[ -n "$previous_tag" ]]; then
    export IMAGE_TAG="$previous_tag"
    echo "Restoring last healthy images: $IMAGE_TAG" >&2
    "${compose[@]}" up -d --wait --wait-timeout 180
  else
    echo 'No previously healthy deployment is recorded; automatic rollback is unavailable.' >&2
  fi
  exit 1
fi
