import { readFileSync, readdirSync } from 'node:fs';
import Ajv from 'ajv';

const base = new URL('../skills/realistic/schemas/', import.meta.url);
const schemas = readdirSync(base).filter(f => f.endsWith('.schema.json'));
const [name, ...files] = process.argv.slice(2);
const file = name + '.schema.json';
if (!schemas.includes(file) || !files.length) {
  console.error('Usage: npm run validate -- <schema> <file.json> [...]');
  console.error('Schemas:', schemas.map(f => f.split('.')[0]).join(', '));
  process.exitCode = 2;
} else {
  const ajv = new Ajv({ strict: true, allErrors: true });
  const validate = ajv.compile(JSON.parse(readFileSync(new URL(file, base), 'utf8')));
  for (const path of files) {
    try {
      const data = JSON.parse(readFileSync(path, 'utf8').replace(/^\uFEFF/, ''));
      if (!validate(data)) throw new Error(ajv.errorsText(validate.errors, { separator: '\n' }));
      console.log(path, 'matches', name);
    } catch (error) {
      console.error(path, error.message);
      process.exitCode = 1;
    }
  }
}
