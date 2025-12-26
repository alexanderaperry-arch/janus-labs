#!/bin/bash
# Sync Janus Labs to public repository
# Run from AoP monorepo root

set -e

PUBLIC_REPO="git@github.com:alexanderaperry-arch/janus-labs.git"
SUBTREE_PREFIX="apps/janus-labs"
BRANCH="${1:-main}"

echo "=== Janus Labs Public Sync ==="
echo "Target: $PUBLIC_REPO"
echo "Branch: $BRANCH"
echo ""

# Check we're in the right directory
if [ ! -d "$SUBTREE_PREFIX" ]; then
    echo "Error: Must run from AoP monorepo root"
    echo "Expected to find: $SUBTREE_PREFIX"
    exit 1
fi

# Add remote if not exists
if ! git remote | grep -q "janus-labs-public"; then
    echo "Adding remote..."
    git remote add janus-labs-public "$PUBLIC_REPO"
fi

# Push subtree
echo "Pushing subtree..."
git subtree push --prefix="$SUBTREE_PREFIX" janus-labs-public "$BRANCH"

echo ""
echo "=== Sync complete ==="
