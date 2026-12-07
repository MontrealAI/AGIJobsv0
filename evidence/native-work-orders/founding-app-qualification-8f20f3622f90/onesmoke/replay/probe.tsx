import React, {useState} from 'react';
import {createRoot} from 'react-dom/client';
import DOMPurify from 'dompurify';
import {MermaidDiagram} from './src/components/MermaidDiagram';
const result = {sanitizerVersion: DOMPurify.version, sanitizedElements: 0};
Object.defineProperty(window, 'oneboxProbe', {value: result});
DOMPurify.addHook('afterSanitizeElements', () => { result.sanitizedElements++; });
function Exercise() {
  const [second, selectSecond] = useState(false);
  return <><MermaidDiagram definition={second ? 'flowchart LR\n  B[Validate] --> C[Settle]' : 'flowchart LR\n  A[Commission] --> B[Validate]'} chartId="onebox-smoke" ariaLabel="Work order dependency"/><button onClick={() => selectSecond(true)}>Next diagram</button></>;
}
createRoot(document.getElementById('root')!).render(<Exercise/>);
