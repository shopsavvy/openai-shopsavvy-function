#!/bin/bash
set -e

echo "=== openai-shopsavvy-function tests ==="

echo "Checking project structure..."
test -f schemas/search_products.json && echo "  schemas/search_products.json exists"
test -f schemas/get_offers.json && echo "  schemas/get_offers.json exists"
test -f schemas/get_price_history.json && echo "  schemas/get_price_history.json exists"
test -f schemas/get_deals.json && echo "  schemas/get_deals.json exists"
test -f examples/example_python.py && echo "  examples/example_python.py exists"
test -f examples/example_typescript.ts && echo "  examples/example_typescript.ts exists"
test -f package.json && echo "  package.json exists"
test -f README.md && echo "  README.md exists"
test -f LICENSE && echo "  LICENSE exists"

echo "Validating JSON schemas..."
for schema in schemas/*.json; do
  python3 -c "import json; json.load(open('$schema'))" && echo "  $(basename $schema) is valid JSON"
done

echo "Checking schema structure..."
for schema in schemas/*.json; do
  python3 -c "
import json
with open('$schema') as f:
    s = json.load(f)
assert 'name' in s, 'Missing name'
assert 'description' in s, 'Missing description'
assert 'parameters' in s, 'Missing parameters'
print(f'  $(basename $schema) has valid function schema structure')
"
done

echo "Checking Python syntax..."
python3 -c "import ast; ast.parse(open('examples/example_python.py').read())" && echo "  example_python.py syntax is valid"

echo ""
echo "All checks passed!"
