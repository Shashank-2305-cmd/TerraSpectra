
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
  fetchUploadedFileDetails,
  uploadHyperspectralImage,
  validateHyperspectralFile,
} from '../../services/uploadService';

import type {
  FileDetailsResponse,
  UploadMetadataResponse,
} from '../../types/prediction';

import { formatBytes } from '../../utils/formatters';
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

  const [uploadMetadata, setUploadMetadata] =
    useState<UploadMetadataResponse | null>(null);

  const [fileDetails, setFileDetails] =
    useState<FileDetailsResponse | null>(null);

  const [uploadSource, setUploadSource] = useState<
    'live-api' | 'demo-simulation' | null
  >(null);

  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewSupported, setPreviewSupported] = useState(false);

  const handleFileSelection = (file: File | null) => {
    setUploadMetadata(null);
    setFileDetails(null);
    setUploadSource(null);
    setErrorMessage(null);
    setProgress(0);
    setStage('idle');

    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }

    setPreviewSupported(false);

    if (!file) {
      setSelectedFile(null);
      return;
    }

    const validationError = validateHyperspectralFile(file);

    setSelectedFile(file);

    if (validationError) {
      setStage('error');
      setStatusMessage('File validation failed');
      setErrorMessage(validationError);
      return;
    }

    setStatusMessage('File validated and ready for upload');

    if (
      file.name.toLowerCase().endsWith('.tif') ||
      file.name.toLowerCase().endsWith('.tiff')
    ) {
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

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();

    setDragActive(false);

    handleFileSelection(event.dataTransfer.files?.[0] ?? null);
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    const validationError = validateHyperspectralFile(selectedFile);

    if (validationError) {
      setStage('error');
      setErrorMessage(validationError);
      return;
    }

    try {
      setErrorMessage(null);
      setUploadMetadata(null);
      setFileDetails(null);
      setUploadSource(null);

      setStage('uploading');
      setStatusMessage('Uploading file to FastAPI...');
      setProgress(5);

      const result = await uploadHyperspectralImage(
        selectedFile,
        (percent) => setProgress(percent)
      );

      setUploadMetadata(result.metadata);
      setUploadSource(result.source);

      if (result.source === 'live-api') {
        setStage('processing');
        setStatusMessage('Retrieving actual file metadata from FastAPI...');

        const details = await fetchUploadedFileDetails(
          result.metadata.file_id
        );

        if (!details) {
          throw new Error(
            'Upload succeeded, but backend metadata was not returned.'
          );
        }

        setFileDetails(details);
        setStage('completed');
        setStatusMessage('File uploaded and metadata verified successfully.');
      } else {
        setStage('completed');
        setStatusMessage('Demo upload completed. No real backend upload occurred.');
      }
    } catch (error: unknown) {
      setStage('error');
      setStatusMessage('Upload or metadata retrieval failed');

      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Unexpected error during file upload.'
      );
    }
  };

  const isBusy = stage === 'uploading' || stage === 'processing';

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
      <div className="terra-card p-5 space-y-5 xl:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-white">
              Hyperspectral Image Ingestion
            </h2>

            <p className="text-xs text-slate-400">
              TIFF, GeoTIFF and HDF5 file upload up to 100 MB
            </p>
          </div>

          <span className="terra-pill border-cyan-500/35 bg-cyan-500/10 text-cyan-300">
            POST /api/v1/upload
          </span>
        </div>

        <div
          onDragEnter={(event) => {
            event.preventDefault();
            setDragActive(true);
          }}
          onDragOver={(event) => {
            event.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={(event) => {
            event.preventDefault();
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
            Drag & drop hyperspectral file here
          </h3>

          <p className="mt-1 max-w-md text-xs text-slate-400">
            Accepted: {ALLOWED_HYPERSPECTRAL_EXTENSIONS.join(', ')} • Maximum
            size: 100 MB
          </p>

          <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
            <input
              ref={inputRef}
              type="file"
              accept=".tif,.tiff,.h5,.hdf5"
              onChange={(event) =>
                handleFileSelection(event.target.files?.[0] ?? null)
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
                const sample = new File(
                  [new Uint8Array(24 * 1024)],
                  'demo_sample.tiff',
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

        <UploadProgress
          file={selectedFile}
          progress={progress}
          stage={stage}
          statusMessage={statusMessage}
          errorMessage={errorMessage}
        />

        {selectedFile && !errorMessage && (
          <div className="rounded-xl border border-[#1d344e] bg-[#08121f] p-4">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-200">
                File Inspection
              </span>

              <span className="text-[11px] text-slate-400">
                {previewSupported ? 'Browser Preview' : 'File Metadata'}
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
                    File selected for backend upload
                  </p>

                  <p className="text-[11px] text-slate-400">
                    Filename: {selectedFile.name}
                  </p>

                  <p className="text-[11px] text-slate-400">
                    Size: {formatBytes(selectedFile.size)}
                  </p>

                  <p className="text-[11px] text-slate-400">
                    MIME: {selectedFile.type || 'application/octet-stream'}
                  </p>
                </div>
              </div>
            )}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
            <Info className="h-3.5 w-3.5 text-cyan-400" />

            <span>
              Live mode uploads and retrieves metadata from FastAPI.
            </span>
          </div>

          <button
            type="button"
            disabled={!selectedFile || !!errorMessage || isBusy}
            onClick={handleUpload}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-5 py-2.5 text-xs font-bold text-[#041019] shadow-glow transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-45"
          >
            <UploadCloud className="h-4 w-4" />

            {isBusy ? 'Uploading...' : 'Upload File'}
          </button>
        </div>
      </div>

      <div className="terra-card p-5 space-y-4 xl:col-span-5">
        <div className="flex items-center justify-between border-b border-[#1a3048] pb-3">
          <div>
            <h3 className="text-sm font-bold text-white">
              Upload Result & File Metadata
            </h3>

            <p className="text-xs text-slate-400">
              Verified backend response
            </p>
          </div>

          {uploadSource && (
            <span
              className={`terra-pill ${
                uploadSource === 'live-api'
                  ? 'border-emerald-500/35 bg-emerald-500/15 text-emerald-300'
                  : 'border-amber-500/35 bg-amber-500/15 text-amber-300'
              }`}
            >
              {uploadSource === 'live-api' ? 'Live FastAPI' : 'Demo'}
            </span>
          )}
        </div>

        {!uploadMetadata ? (
          <div className="flex h-80 flex-col items-center justify-center rounded-xl border border-dashed border-[#1d344e] bg-[#08121f]/60 p-6 text-center">
            <Cpu className="h-10 w-10 text-slate-600" />

            <p className="mt-3 text-sm font-medium text-slate-300">
              No file uploaded yet
            </p>

            <p className="mt-1 max-w-xs text-xs text-slate-500">
              Select a TIFF or HDF5 file and click Upload File to send it to
              the FastAPI backend.
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-3.5">
              <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
                <CheckCircle2 className="h-4 w-4" />

                <span>
                  {uploadSource === 'live-api'
                    ? 'File uploaded successfully'
                    : 'Demo upload completed'}
                </span>
              </div>

              <p className="mt-2 text-[11px] text-slate-300">
                {uploadMetadata.message}
              </p>
            </div>

            <div className="space-y-3 rounded-xl border border-[#1d344e] bg-[#08121f] p-3 text-xs">
              <div>
                <span className="text-slate-400">Filename</span>

                <p className="mt-1 break-all font-medium text-white">
                  {uploadMetadata.filename}
                </p>
              </div>

              <div>
                <span className="text-slate-400">File ID</span>

                <p className="mt-1 break-all font-mono text-cyan-300">
                  {uploadMetadata.file_id}
                </p>
              </div>

              <div>
                <span className="text-slate-400">File Type</span>

                <p className="mt-1 text-white">
                  {uploadMetadata.file_type}
                </p>
              </div>

              <div>
                <span className="text-slate-400">Upload Status</span>

                <p className="mt-1 text-emerald-300">
                  {uploadMetadata.status}
                </p>
              </div>

              {fileDetails?.file && (
                <>
                  <div>
                    <span className="text-slate-400">Stored Filename</span>

                    <p className="mt-1 break-all text-white">
                      {fileDetails.file.stored_filename}
                    </p>
                  </div>

                  <div>
                    <span className="text-slate-400">Actual File Size</span>

                    <p className="mt-1 text-white">
                      {formatBytes(fileDetails.file.size_bytes)}
                    </p>
                  </div>

                  <div>
                    <span className="text-slate-400">Uploaded At</span>

                    <p className="mt-1 break-all text-white">
                      {new Date(fileDetails.file.uploaded_at).toLocaleString()}
                    </p>
                  </div>

                  <div>
                    <span className="text-slate-400">Metadata Status</span>

                    <p className="mt-1 text-emerald-300">
                      {fileDetails.file.status}
                    </p>
                  </div>
                </>
              )}
            </div>

            <div className="rounded-xl border border-amber-500/30 bg-amber-950/20 p-3 text-xs">
              <div className="flex items-center gap-2 font-semibold text-amber-300">
                <Info className="h-4 w-4" />
                ML Analysis Pending
              </div>

              <p className="mt-2 text-[11px] leading-relaxed text-slate-300">
                File upload and metadata retrieval are complete. Real crop
                disease predictions, risk percentages, confidence scores and
                geospatial heatmaps will appear after the ML inference API is
                integrated and verified.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
