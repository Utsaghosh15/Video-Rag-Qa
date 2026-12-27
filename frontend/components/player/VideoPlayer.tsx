"use client";

import { forwardRef, useImperativeHandle, useRef } from "react";

export interface VideoPlayerHandle {
  seekTo: (seconds: number) => void;
}

export const VideoPlayer = forwardRef<VideoPlayerHandle, { src: string }>(
  function VideoPlayer({ src }, ref) {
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
      <section className="panel stack">
        <h2>Player</h2>
        <video
          ref={videoRef}
          src={src}
          controls
          style={{ width: "100%", borderRadius: 8, background: "#000" }}
        />
      </section>
    );
  },
);
