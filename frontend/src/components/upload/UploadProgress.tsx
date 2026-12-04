import React from 'react';
import { CheckCircle2, FileCode2, Loader2, ShieldAlert } from 'lucide-react';
import { formatBytes } from '../../utils/formatters';

export type UploadStage =
  | 'idle'
  | 'validating'
  | 'uploading'
  | 'processing'
  | 'completed'
  | 'error';

interface UploadProgressProps {
  file: File | null;
  progress: number;
  stage: UploadStage;
  statusMessage: string;
  errorMessage: string | null;
}

export const UploadProgress: React.FC<UploadProgressProps> = ({
  file,
  progress,
  stage,
  statusMessage,
  errorMessage,
}) => {
  if (!file && !errorMessage) return null;

  const isRunning = stage === 'uploading' || stage === 'processing' || stage === 'validating';

  return (
    <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-4 space-y-3">
      {file && (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-cyan-500/30 bg-cyan-500/10 text-cyan-300">
              <FileCode2 className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-white">
                {file.name}
              </div>
              <div className="text-xs text-slate-400">
                Size: {formatBytes(file.size)} • Format:{' '}
                {file.name.split('.').pop()?.toUpperCase() || 'UNKNOWN'}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {isRunning && (
              <span className="terra-pill border-cyan-500/35 bg-cyan-500/10 text-cyan-300">
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                {stage === 'processing' ? 'Processing Cube...' : `${progress}%`}
              </span>
            )}
            {stage === 'completed' && (
              <span className="terra-pill border-emerald-500/35 bg-emerald-500/10 text-emerald-300">
                <CheckCircle2 className="h-3.5 w-3.5" />
                Analysis Complete
              </span>
            )}
            {stage === 'error' && (
              <span className="terra-pill border-rose-500/35 bg-rose-500/10 text-rose-300">
                <ShieldAlert className="h-3.5 w-3.5" />
                Validation / Upload Error
              </span>
            )}
          </div>
        </div>
      )}

      {/* Progress Bar */}
      {file && (
        <div className="space-y-1.5">
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-300">{statusMessage}</span>
            <span className="font-mono text-cyan-300">{progress}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-[#112237]">
            <div
              className={`h-full rounded-full transition-all duration-300 ${
                stage === 'error'
                  ? 'bg-rose-500'
                  : stage === 'completed'
                    ? 'bg-emerald-500'
                    : 'bg-gradient-to-r from-emerald-400 to-cyan-400'
              }`}
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {errorMessage && (
        <div className="rounded-lg border border-rose-500/35 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {errorMessage}
        </div>
      )}
    </div>
  );
};
