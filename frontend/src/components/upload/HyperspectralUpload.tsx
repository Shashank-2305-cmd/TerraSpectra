import React, { useRef, useState } from 'react';
import {
  CheckCircle2,
  Cpu,
  FileSpreadsheet,
  Info,
  Sparkles,
  UploadCloud,
} from 'lucide-react';
import {
  ALLOWED_HYPERSPECTRAL_EXTENSIONS,
  runHyperspectralAnalysis,
  uploadHyperspectralImage,
  validateHyperspectralFile,
} from '../../services/uploadService';
import { PipelineAnalysisResult } from '../../types/prediction';
import { formatBytes, getRiskBadgeClasses } from '../../utils/formatters';
import { UploadProgress, UploadStage } from './UploadProgress';

export const HyperspectralUpload: React.FC = () => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState<UploadStage>('idle');
  const [statusMessage, setStatusMessage] = useState(
    'Ready for hyperspectral file ingestion'
  );
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] =
    useState<PipelineAnalysisResult | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewSupported, setPreviewSupported] = useState(false);

  const handleFileSelection = (file: File | null) => {
    setAnalysisResult(null);
    setProgress(0);

    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    setPreviewSupported(false);

    if (!file) return;

    const validationError = validateHyperspectralFile(file);
    if (validationError) {
      setSelectedFile(file);
      setStage('error');
      setStatusMessage('File validation failed');
      setErrorMessage(validationError);
      return;
    }

    setSelectedFile(file);
    setErrorMessage(null);
    setStage('idle');
    setStatusMessage('Validated and ready for upload & spectral analysis');

    // Attempt native image preview safely; browsers cannot render multi-band HDF5 or 16-bit GeoTIFF
    if (file.name.toLowerCase().endsWith('.tif') || file.name.toLowerCase().endsWith('.tiff')) {
      const candidateUrl = URL.createObjectURL(file);
      const probe = new Image();
      probe.onload = () => {
        setPreviewUrl(candidateUrl);
        setPreviewSupported(true);
      };
      probe.onerror = () => {
        URL.revokeObjectURL(candidateUrl);
        setPreviewSupported(false);
      };
      probe.src = candidateUrl;
    }
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    const file = e.dataTransfer.files?.[0] ?? null;
    handleFileSelection(file);
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    const validationError = validateHyperspectralFile(selectedFile);
    if (validationError) {
      setStage('error');
      setErrorMessage(validationError);
      return;
    }

    try {
      setErrorMessage(null);
      setStage('uploading');
      setStatusMessage('Uploading hyperspectral cube to FastAPI (/api/v1/upload)...');
      setProgress(5);

      const { metadata, source } = await uploadHyperspectralImage(
        selectedFile,
        (pct) => setProgress(pct)
      );

      setStage('processing');
      setStatusMessage(
        'Running spectral normalization, PCA reduction & 3D-CNN + ViT inference...'
      );

      const result = await runHyperspectralAnalysis(
        selectedFile,
        metadata,
        source
      );

      setAnalysisResult(result);
      setStage('completed');
      setStatusMessage(
        result.sourceMode === 'live-api'
          ? 'Live FastAPI inference completed successfully'
          : 'Completed with simulated analysis preview (Demo Mode)'
      );
    } catch (err) {
      setStage('error');
      setStatusMessage('Upload or processing failed');
      setErrorMessage(
        err instanceof Error
          ? err.message
          : 'Unexpected error while uploading hyperspectral image.'
      );
    }
  };

  const isBusy = stage === 'uploading' || stage === 'processing';

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
      {/* Left: Dropzone & Upload Controls */}
      <div className="terra-card p-5 space-y-5 xl:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-white">
              Hyperspectral Image Ingestion
            </h2>
            <p className="text-xs text-slate-400">
              Supports multi-band GeoTIFF ({'.tif, .tiff'}) and HDF5 ({'.h5, .hdf5'}) cubes up to 100 MB
            </p>
          </div>
          <span className="terra-pill border-cyan-500/35 bg-cyan-500/10 text-cyan-300">
            POST /api/v1/upload
          </span>
        </div>

        {/* Drag and Drop Area */}
        <div
          onDragEnter={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={(e) => {
            e.preventDefault();
            setDragActive(false);
          }}
          onDrop={handleDrop}
          className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition-all ${
            dragActive
              ? 'border-emerald-400 bg-emerald-500/10 shadow-glow'
              : 'border-[#223e5e] bg-[#08121f]/80 hover:border-cyan-500/50'
          }`}
        >
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-emerald-500/30 bg-emerald-500/15 text-emerald-400">
            <UploadCloud className="h-7 w-7" />
          </div>
          <h3 className="mt-4 text-sm font-semibold text-white">
            Drag & drop hyperspectral raster cube here
          </h3>
          <p className="mt-1 max-w-md text-xs text-slate-400">
            Accepted extensions: {ALLOWED_HYPERSPECTRAL_EXTENSIONS.join(', ')} • Max
            payload: 100 MB (validated on client & FastAPI backend)
          </p>

          <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
            <input
              ref={inputRef}
              type="file"
              accept=".tif,.tiff,.h5,.hdf5"
              onChange={(e) =>
                handleFileSelection(e.target.files?.[0] ?? null)
              }
              className="hidden"
            />
            <button
              type="button"
              disabled={isBusy}
              onClick={() => inputRef.current?.click()}
              className="rounded-xl border border-cyan-500/40 bg-cyan-500/15 px-4 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/25 disabled:opacity-50"
            >
              Select Hyperspectral File
            </button>

            <button
              type="button"
              disabled={isBusy}
              onClick={() => {
                // Create a small synthetic sample .tiff File in memory for instant testing
                const demoBytes = new Uint8Array(24 * 1024);
                const sample = new File(
                  [demoBytes],
                  'demo_wheat_yellow_rust_138bands.tiff',
                  { type: 'image/tiff' }
                );
                handleFileSelection(sample);
              }}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#1d344e] bg-[#0f1e30] px-4 py-2 text-xs font-medium text-slate-300 transition hover:border-emerald-500/40 hover:text-white disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5 text-amber-400" />
              Load Sample .TIFF
            </button>
          </div>
        </div>

        {/* Upload Progress & Validation */}
        <UploadProgress
          file={selectedFile}
          progress={progress}
          stage={stage}
          statusMessage={statusMessage}
          errorMessage={errorMessage}
        />

        {/* File Preview / Non-browser-renderable Cube Metadata */}
        {selectedFile && !errorMessage && (
          <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-4">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-200">
                Raster Inspection & Preview
              </span>
              <span className="text-[11px] text-slate-400">
                {previewSupported ? 'Browser Preview' : 'Scientific Cube Metadata'}
              </span>
            </div>

            {previewSupported && previewUrl ? (
              <img
                src={previewUrl}
                alt={selectedFile.name}
                className="max-h-56 w-full rounded-lg border border-[#1d344e] object-contain bg-black/40"
              />
            ) : (
              <div className="flex items-start gap-3 rounded-lg border border-[#1a3048] bg-[#0c1a2c] p-3 text-xs">
                <FileSpreadsheet className="mt-0.5 h-5 w-5 shrink-0 text-cyan-400" />
                <div className="space-y-1 text-slate-300">
                  <p className="font-medium text-white">
                    Multi-band scientific format detected — direct RGB browser preview unavailable
                  </p>
                  <p className="text-[11px] text-slate-400">
                    Filename: <code className="text-cyan-300">{selectedFile.name}</code> •
                    Size: <code className="text-cyan-300">{formatBytes(selectedFile.size)}</code> •
                    MIME: <code className="text-cyan-300">{selectedFile.type || 'application/octet-stream'}</code>
                  </p>
                  <p className="text-[11px] text-slate-400">
                    Full spectral band inspection (138–854 bands) and PCA tiling run server-side via Rasterio / HDF5.
                  </p>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Analyze Action Button */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
            <Info className="h-3.5 w-3.5 text-cyan-400" />
            <span>
              Uploads to FastAPI when Live Mode is enabled; otherwise previews simulated inference.
            </span>
          </div>

          <button
            type="button"
            disabled={!selectedFile || !!errorMessage || isBusy}
            onClick={handleAnalyze}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-5 py-2.5 text-xs font-bold text-[#041019] shadow-glow transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-45"
          >
            <Cpu className="h-4 w-4" />
            {isBusy ? 'Analyzing Hyperspectral Cube...' : 'Analyze Image'}
          </button>
        </div>
      </div>

      {/* Right: Prediction Results Panel */}
      <div className="terra-card p-5 space-y-4 xl:col-span-5">
        <div className="flex items-center justify-between border-b border-[#1a3048] pb-3">
          <div>
            <h3 className="text-sm font-bold text-white">
              Inference Output & Spectral Summary
            </h3>
            <p className="text-xs text-slate-400">
              Classification results after ingestion & tiling
            </p>
          </div>
          {analysisResult && (
            <span
              className={`terra-pill ${
                analysisResult.sourceMode === 'live-api'
                  ? 'border-emerald-500/35 bg-emerald-500/15 text-emerald-300'
                  : 'border-amber-500/35 bg-amber-500/15 text-amber-300'
              }`}
            >
              {analysisResult.sourceMode === 'live-api'
                ? 'FastAPI Live'
                : 'Demo Simulation'}
            </span>
          )}
        </div>

        {!analysisResult ? (
          <div className="flex h-80 flex-col items-center justify-center rounded-xl border border-dashed border-[#1d344e] bg-[#08121f]/60 p-6 text-center">
            <Cpu className="h-10 w-10 text-slate-600" />
            <p className="mt-3 text-sm font-medium text-slate-300">
              No hyperspectral analysis executed yet
            </p>
            <p className="mt-1 max-w-xs text-xs text-slate-500">
              Select or drop a `.tif`, `.tiff`, `.h5`, or `.hdf5` file and click
              <strong className="text-emerald-400"> Analyze Image</strong> to inspect predictions.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-3.5">
              <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
                <CheckCircle2 className="h-4 w-4" />
                <span>{analysisResult.predictedDisease}</span>
              </div>
              <p className="mt-1 text-[11px] text-slate-300">
                Model: {analysisResult.modelName} • File ID:{' '}
                <code className="text-cyan-300">{analysisResult.fileId}</code>
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
                <span className="text-slate-400">Risk Percentage</span>
                <div className="mt-1 font-mono text-xl font-bold text-amber-300">
                  {analysisResult.summary.risk_percentage}%
                </div>
              </div>
              <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
                <span className="text-slate-400">Model Confidence</span>
                <div className="mt-1 font-mono text-xl font-bold text-cyan-300">
                  {Math.round(analysisResult.confidence * 100)}%
                </div>
              </div>
              <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
                <span className="text-slate-400">Healthy Pixels</span>
                <div className="mt-1 font-mono text-base font-bold text-emerald-300">
                  {analysisResult.summary.healthy_pixels.toLocaleString()}
                </div>
              </div>
              <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3">
                <span className="text-slate-400">Stressed Pixels</span>
                <div className="mt-1 font-mono text-base font-bold text-rose-300">
                  {analysisResult.summary.stressed_pixels.toLocaleString()}
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-3 text-xs space-y-2">
              <div className="font-semibold text-slate-200">
                Sample Geospatial Tile Predictions
              </div>
              <div className="space-y-1.5">
                {analysisResult.predictions.map((tile) => (
                  <div
                    key={tile.tile_id}
                    className="flex items-center justify-between rounded-lg bg-[#0d1c2e] px-2.5 py-1.5"
                  >
                    <div>
                      <span className="font-mono text-cyan-300">
                        {tile.tile_id}
                      </span>{' '}
                      <span className="text-slate-400">
                        ({tile.latitude.toFixed(3)}, {tile.longitude.toFixed(3)})
                      </span>
                    </div>
                    <span
                      className={`terra-pill text-[10px] ${getRiskBadgeClasses(
                        tile.risk_level
                      )}`}
                    >
                      {tile.class} • {Math.round(tile.confidence * 100)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <p className="rounded-lg border border-[#1a3048] bg-[#08121f] p-2.5 text-[11px] text-slate-400">
              {analysisResult.notes}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
