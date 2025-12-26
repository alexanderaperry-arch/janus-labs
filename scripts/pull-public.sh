#!/bin/bash
# Pull contributions from public repository
# Run from AoP monorepo root

set -e

PUBLIC_REPO="git@github.com:alexanderaperry-arch/janus-labs.git"
SUBTREE_PREFIX="apps/janus-labs"
BRANCH="${1:-main}"

echo "=== Janus Labs Pull from Public ==="
echo "Source: $PUBLIC_REPO"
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

# Fetch and pull subtree
echo "Fetching..."
git fetch janus-labs-public "$BRANCH"

echo "Pulling subtree..."
git subtree pull --prefix="$SUBTREE_PREFIX" janus-labs-public "$BRANCH" -m "Merge upstream janus-labs contributions"

echo ""
echo "=== Pull complete ==="
