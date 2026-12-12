import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { VRM, VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";
import { speechLevel } from "../../lib/speech";
import type { AvatarMood } from "../../lib/types";

/**
 * Renders a user-imported VRM avatar with idle breathing, blinking, gaze, mood expressions
 * and lip sync driven by the real speech loudness.
 */
export function VrmAvatar({
  url,
  mood,
  onError,
  quality = "balanced",
}: {
  url: string;
  mood: AvatarMood;
  onError: (msg: string) => void;
  quality?: "low" | "balanced" | "high";
}) {
  const mountRef = useRef<HTMLDivElement>(null);
  const moodRef = useRef<AvatarMood>(mood);
  const [loading, setLoading] = useState(true);
  moodRef.current = mood;

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;
    let disposed = false;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: quality !== "low", alpha: true, powerPreference: "low-power" });
    } catch {
      onError("WebGL is not available on this computer.");
      return;
    }
    const pixelRatio = quality === "high" ? window.devicePixelRatio : quality === "low" ? 0.75 : Math.min(1.5, window.devicePixelRatio);
    renderer.setPixelRatio(pixelRatio);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    mount.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 20);
    camera.position.set(0, 1.38, 1.55);
    camera.lookAt(0, 1.32, 0);

    scene.add(new THREE.AmbientLight(0xffffff, 0.9));
    const key = new THREE.DirectionalLight(0xfff0ff, 1.6);
    key.position.set(1, 2, 2);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0xb388ff, 1.1);
    rim.position.set(-2, 1.5, -1.5);
    scene.add(rim);

    const lookTarget = new THREE.Object3D();
    lookTarget.position.set(0, 1.35, 1.5);
    scene.add(lookTarget);

    let vrm: VRM | null = null;
    const loader = new GLTFLoader();
    loader.register((parser) => new VRMLoaderPlugin(parser));
    loader.load(
      url,
      (gltf) => {
        if (disposed) return;
        vrm = gltf.userData.vrm as VRM;
        if (!vrm) {
          onError("This file is not a valid VRM avatar.");
          return;
        }
        VRMUtils.removeUnnecessaryVertices(gltf.scene);
        VRMUtils.combineSkeletons(gltf.scene);
        VRMUtils.rotateVRM0(vrm);
        vrm.scene.traverse((o) => (o.frustumCulled = false));
        if (vrm.lookAt) vrm.lookAt.target = lookTarget;
        // Relax arms out of the T-pose.
        const h = vrm.humanoid;
        h.getNormalizedBoneNode("leftUpperArm")?.rotation.set(0, 0, -1.2);
        h.getNormalizedBoneNode("rightUpperArm")?.rotation.set(0, 0, 1.2);
        h.getNormalizedBoneNode("leftLowerArm")?.rotation.set(0, 0, -0.15);
        h.getNormalizedBoneNode("rightLowerArm")?.rotation.set(0, 0, 0.15);
        // Frame the head regardless of avatar height.
        const head = h.getNormalizedBoneNode("head");
        if (head) {
          const p = new THREE.Vector3();
          head.getWorldPosition(p);
          camera.position.set(0, p.y + 0.02, 1.35);
          camera.lookAt(0, p.y - 0.08, 0);
          lookTarget.position.set(0, p.y, 1.5);
        }
        scene.add(vrm.scene);
        setLoading(false);
      },
      undefined,
      () => onError("Could not load the avatar file."),
    );

    const resize = () => {
      const { clientWidth: w, clientHeight: hgt } = mount;
      renderer.setSize(w, hgt, false);
      renderer.domElement.style.width = "100%";
      renderer.domElement.style.height = "100%";
      camera.aspect = w / Math.max(1, hgt);
      camera.updateProjectionMatrix();
    };
    const ro = new ResizeObserver(resize);
    ro.observe(mount);
    resize();

    const clock = new THREE.Clock();
    let nextBlink = 2;
    let blinkT = -1;
    let mouth = 0;
    const expr: Record<string, number> = { happy: 0, relaxed: 0, surprised: 0 };

    const tick = () => {
      if (disposed) return;
      const dt = clock.getDelta();
      const t = clock.elapsedTime;
      if (vrm) {
        const em = vrm.expressionManager;
        const m = moodRef.current;
        // Mood -> expression targets, eased.
        const target = {
          happy: m === "speaking" ? 0.35 : m === "idle" ? 0.25 : 0,
          relaxed: m === "listening" ? 0.5 : m === "thinking" ? 0.3 : 0,
          surprised: 0,
        };
        for (const k of Object.keys(expr)) {
          expr[k] += ((target as Record<string, number>)[k] - expr[k]) * Math.min(1, dt * 4);
          em?.setValue(k, expr[k]);
        }
        // Lip sync from real audio loudness.
        const level = speechLevel.get();
        mouth += (level - mouth) * Math.min(1, dt * 18);
        em?.setValue("aa", Math.min(1, mouth * 1.4));
        em?.setValue("oh", Math.min(1, mouth * 0.4));
        // Blink.
        if (t > nextBlink && blinkT < 0) blinkT = 0;
        if (blinkT >= 0) {
          blinkT += dt;
          const v = blinkT < 0.08 ? blinkT / 0.08 : Math.max(0, 1 - (blinkT - 0.08) / 0.1);
          em?.setValue("blink", v);
          if (blinkT > 0.18) {
            blinkT = -1;
            nextBlink = t + 2 + Math.random() * 4;
          }
        }
        // Idle breathing / sway; head tilt when thinking.
        const h = vrm.humanoid;
        const spine = h.getNormalizedBoneNode("spine");
        if (spine) spine.rotation.x = Math.sin(t * 1.4) * 0.015;
        const neck = h.getNormalizedBoneNode("neck");
        if (neck) {
          neck.rotation.y = Math.sin(t * 0.5) * 0.06;
          neck.rotation.z = m === "thinking" ? 0.12 : Math.sin(t * 0.7) * 0.03;
        }
        lookTarget.position.x = Math.sin(t * 0.35) * 0.25;
        vrm.update(dt);
      }
      renderer.render(scene, camera);
      raf = requestAnimationFrame(tick);
    };
    let raf = requestAnimationFrame(tick);

    return () => {
      disposed = true;
      cancelAnimationFrame(raf);
      ro.disconnect();
      if (vrm) VRMUtils.deepDispose(vrm.scene);
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [url, quality, onError]);

  return (
    <div className="relative h-full w-full">
      <div ref={mountRef} className="absolute inset-0" />
      {loading && (
        <div className="absolute inset-0 flex items-center justify-center text-sm text-violet-300/80">Loading avatar…</div>
      )}
    </div>
  );
}
