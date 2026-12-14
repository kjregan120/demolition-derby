// Finishes the GitHub Pages build (npm run build:pages): .nojekyll stops GitHub Pages from running the
// files through Jekyll.
import { writeFileSync } from 'node:fs';

const out = new URL('../dist-pages/', import.meta.url);
writeFileSync(new URL('.nojekyll', out), '');
console.log('dist-pages is ready for the gh-pages branch');
