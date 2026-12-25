import { useId, useRef, useState, type DragEvent } from "react";
import { formatBytes } from "../lib/format";
import { ACCEPT_ATTRIBUTE } from "../lib/validation";

interface Props {
  file: File | null;
  onFile(file: File | null): void;
  maxMb: number;
  error?: string | null;
  disabled?: boolean;
}

/** Drag-and-drop area with a regular file picker for keyboard and screen-reader users. */
export function FileDrop({ file, onFile, maxMb, error, disabled }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const hintId = useId();

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    if (disabled) return;
    const dropped = event.dataTransfer.files?.[0];
    if (dropped) onFile(dropped);
  }

  return (
    <div>
      <div
        onDragOver={(event) => {
          event.preventDefault();
          if (!disabled) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={`rounded-lg border-2 border-dashed px-4 py-8 text-center transition-colors ${
          dragging ? "border-indigo-500 bg-indigo-50" : error ? "border-red-300 bg-red-50/40" : "border-slate-300 bg-slate-50"
        }`}
      >
        <svg className="mx-auto h-10 w-10 text-slate-400" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path
            d="M12 16V4m0 0-4 4m4-4 4 4M4 16v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        <p className="mt-2 text-slate-700">
          Drag a contract here, or{" "}
          <button
            type="button"
            disabled={disabled}
            onClick={() => inputRef.current?.click()}
            className="font-medium text-indigo-700 underline underline-offset-2 hover:text-indigo-800 disabled:text-slate-400"
          >
            choose a file
          </button>
        </p>
        <p id={hintId} className="mt-1 text-xs text-slate-500">
          PDF, DOCX or TXT · up to {maxMb} MB
        </p>
        <input
          ref={inputRef}
          type="file"
          tabIndex={-1}
          className="sr-only"
          accept={ACCEPT_ATTRIBUTE}
          aria-describedby={hintId}
          aria-label="Contract file"
          disabled={disabled}
          onChange={(event) => {
            onFile(event.target.files?.[0] ?? null);
            event.target.value = "";
          }}
        />
      </div>
      {file && (
        <div className="mt-2 flex items-center justify-between gap-3 rounded-md bg-white px-3 py-2 text-sm ring-1 ring-slate-200">
          <span className="min-w-0 truncate text-slate-800" title={file.name}>
            {file.name}
          </span>
          <span className="flex shrink-0 items-center gap-3">
            <span className="text-slate-500">{formatBytes(file.size)}</span>
            {!disabled && (
              <button type="button" className="text-slate-500 hover:text-slate-800" onClick={() => onFile(null)}>
                Remove
              </button>
            )}
          </span>
        </div>
      )}
      {error && (
        <p role="alert" className="mt-2 text-sm text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}
