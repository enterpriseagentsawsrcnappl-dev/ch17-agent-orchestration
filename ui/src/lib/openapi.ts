/** Turns the FastAPI OpenAPI document into one row per operation. */

export type OpenApiSpec = {
  info?: { title?: string; version?: string; description?: string };
  paths: Record<string, Record<string, OpenApiOperation | undefined>>;
};

export interface OpenApiOperation {
  summary?: string;
  tags?: string[];
  requestBody?: { content?: Record<string, { schema?: SchemaRef }> };
  responses?: Record<string, { content?: Record<string, { schema?: SchemaRef }> }>;
}

interface SchemaRef {
  $ref?: string;
  type?: string;
  items?: SchemaRef;
}

export interface OperationRow {
  method: string;
  path: string;
  summary: string;
  tags: string[];
  requestModel: string | null;
  responseModel: string | null;
  statuses: string[];
}

const METHODS = ['get', 'post', 'put', 'patch', 'delete'] as const;

function modelName(schema: SchemaRef | undefined): string | null {
  if (!schema) return null;
  if (schema.$ref) return schema.$ref.split('/').pop() ?? null;
  if (schema.type === 'array' && schema.items) {
    const inner = modelName(schema.items);
    return inner ? `list[${inner}]` : 'list';
  }
  return schema.type ?? null;
}

/** Every operation in the document, in path order. Used by the API reference page and its tests. */
export function listOperations(spec: OpenApiSpec): OperationRow[] {
  const rows: OperationRow[] = [];
  for (const [path, item] of Object.entries(spec.paths)) {
    for (const method of METHODS) {
      const op = item[method];
      if (!op) continue;
      const okCode = Object.keys(op.responses ?? {}).find((c) => c === '200' || c === '201');
      const okResponse = okCode ? op.responses?.[okCode] : undefined;
      rows.push({
        method: method.toUpperCase(),
        path,
        summary: op.summary ?? '',
        tags: op.tags ?? [],
        requestModel: modelName(op.requestBody?.content?.['application/json']?.schema),
        responseModel: modelName(okResponse?.content?.['application/json']?.schema),
        statuses: Object.keys(op.responses ?? {}),
      });
    }
  }
  return rows;
}
