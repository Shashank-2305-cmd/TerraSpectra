import { useCallback, useEffect, useState } from 'react';

export function useHistoricalPlayback(totalSteps: number, initialStep?: number) {
  const lastIndex = Math.max(0, totalSteps - 1);
  const [currentStep, setCurrentStep] = useState<number>(
    initialStep !== undefined ? Math.min(initialStep, lastIndex) : lastIndex
  );
  const [isPlaying, setIsPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(1400);

  useEffect(() => {
    if (!isPlaying || totalSteps <= 1) return;
    const timer = window.setInterval(() => {
      setCurrentStep((prev) => (prev >= lastIndex ? 0 : prev + 1));
    }, speedMs);

    return () => window.clearInterval(timer);
  }, [isPlaying, speedMs, lastIndex, totalSteps]);

  const togglePlay = useCallback(() => {
    setIsPlaying((prev) => !prev);
  }, []);

  const nextStep = useCallback(() => {
    setIsPlaying(false);
    setCurrentStep((prev) => Math.min(lastIndex, prev + 1));
  }, [lastIndex]);

  const prevStep = useCallback(() => {
    setIsPlaying(false);
    setCurrentStep((prev) => Math.max(0, prev - 1));
  }, []);

  const resetToLatest = useCallback(() => {
    setIsPlaying(false);
    setCurrentStep(lastIndex);
  }, [lastIndex]);

  return {
    currentStep,
    setCurrentStep,
    isPlaying,
    setIsPlaying,
    speedMs,
    setSpeedMs,
    togglePlay,
    nextStep,
    prevStep,
    resetToLatest,
  };
}
