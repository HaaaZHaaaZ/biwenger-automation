#!/usr/bin/env bash
# Script robusto para crear y publicar tag v15.0.2
# Valida rama, HEAD limpio, y verifica consistencia local/remoto

set -euo pipefail

# Helper para comandos git con manejo de errores
run() {
    local description="$1"; shift
    local result
    result=$(git "$@" 2>&1) && echo "$result" || {
        echo "❌ Error: $description"
        echo "   Comando: git $*"
        echo "   Output: $result"
        exit 1
    }
}

cd /opt/data/proyectos/biwenger-automation

echo "=== Validaciones previas ==="

# Verificar rama main
CURRENT_BRANCH=$(run "Obtener rama actual" rev-parse --abbrev-ref HEAD)
if [ "$CURRENT_BRANCH" != "main" ]; then
    echo "❌ Error: No estás en la rama 'main', estás en '$CURRENT_BRANCH'"
    exit 1
fi

# Verificar árbol limpio (solo commits pendientes de push)
AHEAD=$(run "Verificar commits por subir" rev-list --count origin/main..HEAD)
if [ "$AHEAD" -gt 0 ]; then
    echo "✅ Hay $AHEAD commits sin subir (necesario para v15.0.2)"
else
    echo "⚠️  HEAD ya está actualizado en origin/main"
fi

# Obtener el commit actual
HEAD_SHA=$(run "Obtener SHA de HEAD" rev-parse HEAD)
echo "📍 HEAD actual: ${HEAD_SHA:0:8}"

# Verificar tags existentes
echo ""
echo "=== Tags existentes ==="
run "Listar tags" tag -l 'v*' | sort -V
echo ""

# Crear el nuevo tag v15.0.2 (tag ligero, no anotado)
echo "=== Creando tag v15.0.2 ==="
run "Crear tag v15.0.2" tag -a v15.0.2 -m "Biwenger Auto-Trader v15.0.2 - cron sin IA, script cron_biwenger.sh"

NEW_TAG_SHA=$(run "Obtener SHA del nuevo tag" rev-parse v15.0.2^{commit})
echo "📍 Tag v15.0.2 apunta a: ${NEW_TAG_SHA:0:8}"

# Verificar que el tag apunta al mismo commit que HEAD
if [ "$NEW_TAG_SHA" != "$HEAD_SHA" ]; then
    echo "❌ Error: El tag v15.0.2 no apunta a HEAD (posible error de create-annotated)"
    run "Eliminar tag incorrecto" tag -d v15.0.2
    exit 1
fi

echo "✅ Tag v15.0.2 creado correctamente sobre HEAD"

# Push de los commits y el tag
echo ""
echo "=== Subiendo cambios ==="
run "Push de commits" push origin main
run "Push del tag v15.0.2" push origin v15.0.2

# Verificación final
echo ""
echo "=== Verificación final ==="

# Verificar HEAD local
LOCAL_SHA=$(run "Obtener HEAD local" rev-parse HEAD)
echo "📍 HEAD local: ${LOCAL_SHA:0:8}"

# Verificar HEAD remoto
REMOTE_SHA=$(run "Obtener HEAD remoto" rev-parse origin/main)
echo "📍 HEAD remoto: ${REMOTE_SHA:0:8}"

# Verificar tag remoto
TAG_REMOTE_SHA=$(run "Obtener tag remoto" ls-remote --tags origin refs/tags/v15.0.2 | cut -f1)
TAG_REMOTE_SHA=${TAG_REMOTE_SHA:0:40}  # SHA de 40 caracteres
echo "📍 Tag remoto:  ${TAG_REMOTE_SHA:0:8}"

# Comparaciones
if [ "$LOCAL_SHA" != "$REMOTE_SHA" ]; then
    echo "❌ Error: Desfase entre HEAD local y remoto"
    exit 1
fi

if [ "$LOCAL_SHA" != "$(run rev-parse v15.0.2^{commit})" ]; then
    echo "❌ Error: Tag local no coincide con HEAD"
    exit 1
fi

if [ "$TAG_REMOTE_SHA" != "$LOCAL_SHA" ]; then
    echo "❌ Error: Tag remoto no coincide con local"
    exit 1
fi

echo ""
echo "✅ TODO VERIFICADO: v15.0.2 está publico y coherente"
echo "   - HEAD local:  $LOCAL_SHA"
echo "   - HEAD remoto: $REMOTE_SHA"
echo "   - Tag v15.0.2: coherente"