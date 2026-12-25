// A project can copy any one helper without installing a build tool or loader.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';
import ts from 'typescript';

test('each TypeScript helper ships current standalone ESM and declarations', () => {
  const root = fileURLToPath(new URL('../../', import.meta.url));
  const config = ts.getParsedCommandLineOfConfigFile(resolve(root, 'tsconfig.json'), {}, {
    ...ts.sys, onUnRecoverableConfigFileDiagnostic: d => assert.fail(String(d.messageText)),
  });
  const program = ts.createProgram(config.fileNames, config.options);
  const files = new Set();
  const result = program.emit(undefined, (file, source) => {
    assert.equal(readFileSync(file, 'utf8'), source, `Run npm run build to refresh ${relative(root, file)}`);
    if (file.endsWith('.mjs')) {
      const info = ts.preProcessFile(source, true, true);
      assert.deepEqual(info.importedFiles, [], `${file} must run without additional imports`);
    }
    files.add(resolve(file));
  });
  const errors = [...config.errors, ...result.diagnostics];
  assert.equal(errors.length, 0, ts.formatDiagnosticsWithColorAndContext(errors, {
    getCurrentDirectory: () => root, getCanonicalFileName: s => s, getNewLine: () => '\n',
  }));
  const folders = new Set(config.fileNames.map(f => dirname(relative(config.options.rootDir, f))));
  for (const folder of folders) {
    const outputs = ts.sys.readDirectory(resolve(config.options.outDir, folder), ['.mjs', '.d.mts']);
    for (const path of outputs) assert.ok(files.has(resolve(path)), `Orphaned output: ${path}`);
  }
  assert.equal(files.size, 2 * config.fileNames.length);
});
