/* tslint:disable */
/* eslint-disable */

export function cancel_repair(): void;

/**
 * Evaluate a candidate reference recording against a damaged OPFS input.
 */
export function check_reference_opfs(input_handle_id: number, ref_handle_id: number, filename: string): string;

/**
 * Diagnose an in-memory MP4/MOV buffer (Milestone B POC).
 */
export function diagnose_bytes(data: Uint8Array | number[], filename: string): string;

/**
 * Diagnose an OPFS-backed MP4/MOV file using bounded random-access reads.
 */
export function diagnose_opfs_file(input_handle_id: number, filename: string): string;

export function get_engine_info(): string;

export function initialize(): boolean;

/**
 * Repair an OPFS-backed MP4/MOV file, writing output directly to an OPFS output handle.
 */
export function repair_opfs_file(input_handle_id: number, output_handle_id: number, _ref_handle_id: number, filename: string): string;

export type InitInput = RequestInfo | URL | Response | BufferSource | WebAssembly.Module;

export interface InitOutput {
    readonly memory: WebAssembly.Memory;
    readonly cancel_repair: () => void;
    readonly check_reference_opfs: (a: number, b: number, c: number, d: number) => [number, number];
    readonly diagnose_bytes: (a: number, b: number, c: number, d: number) => [number, number];
    readonly diagnose_opfs_file: (a: number, b: number, c: number) => [number, number];
    readonly get_engine_info: () => [number, number];
    readonly initialize: () => number;
    readonly repair_opfs_file: (a: number, b: number, c: number, d: number, e: number) => [number, number];
    readonly __wbindgen_externrefs: WebAssembly.Table;
    readonly __wbindgen_malloc: (a: number, b: number) => number;
    readonly __wbindgen_realloc: (a: number, b: number, c: number, d: number) => number;
    readonly __wbindgen_free: (a: number, b: number, c: number) => void;
    readonly __wbindgen_start: () => void;
}

export type SyncInitInput = BufferSource | WebAssembly.Module;

/**
 * Instantiates the given `module`, which can either be bytes or
 * a precompiled `WebAssembly.Module`.
 *
 * @param {{ module: SyncInitInput }} module - Passing `SyncInitInput` directly is deprecated.
 *
 * @returns {InitOutput}
 */
export function initSync(module: { module: SyncInitInput } | SyncInitInput): InitOutput;

/**
 * If `module_or_path` is {RequestInfo} or {URL}, makes a request and
 * for everything else, calls `WebAssembly.instantiate` directly.
 *
 * @param {{ module_or_path: InitInput | Promise<InitInput> }} module_or_path - Passing `InitInput` directly is deprecated.
 *
 * @returns {Promise<InitOutput>}
 */
export default function __wbg_init (module_or_path?: { module_or_path: InitInput | Promise<InitInput> } | InitInput | Promise<InitInput>): Promise<InitOutput>;
