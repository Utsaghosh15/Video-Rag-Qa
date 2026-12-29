"use client";

import { forwardRef, useImperativeHandle, useRef } from "react";

export interface VideoPlayerHandle {
  seekTo: (seconds: number) => void;
}

export const VideoPlayer = forwardRef<
  VideoPlayerHandle,
  { src: string; onTimeUpdate?: (seconds: number) => void }
>(function VideoPlayer({ src, onTimeUpdate }, ref) {
  const videoRef = useRef<HTMLVideoElement>(null);

  useImperativeHandle(ref, () => ({
    seekTo(seconds: number) {
      const node = videoRef.current;
      if (!node) return;
      node.currentTime = seconds;
      void node.play();
    },
  }));

  return (
    <section className="panel player-card stack">
      <div>
        <p className="eyebrow">Playback</p>
        <h2>Video</h2>
      </div>
      <div className="player-frame">
        <video
          ref={videoRef}
          src={src}
          controls
          onTimeUpdate={(event) => onTimeUpdate?.(event.currentTarget.currentTime)}
        />
      </div>
    </section>
  );
});

