export const componentNames = (system) => Object.fromEntries(system.components.map((c) => [c.id, c.name]))

export const cweUrl = (cwe) => `https://cwe.mitre.org/data/definitions/${cwe.replace('CWE-', '')}.html`
