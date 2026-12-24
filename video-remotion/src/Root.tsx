import React from "react";
import { Composition } from "remotion";
import { CoreExplainer } from "./CoreExplainer";
import manifest from "./narration-manifest.json";

export const RemotionRoot: React.FC = () => {
  const totalFrames = manifest.scenes.reduce((acc, s) => acc + s.durationInFrames, 0);
  return (
    <Composition
      id="CoreExplainer"
      component={CoreExplainer}
      durationInFrames={totalFrames}
      fps={manifest.fps}
      width={1280}
      height={720}
    />
  );
};
