"use client";

import { Component, Suspense, useCallback, useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from "react";
import { Canvas, ThreeEvent, useFrame } from "@react-three/fiber";
import {
  CameraControls,
  CameraControlsImpl,
  Center,
  ContactShadows,
  Environment,
  Html,
  RoundedBox,
  useCursor,
  useGLTF,
  useTexture,
} from "@react-three/drei";
import {
  ArrowLeft,
  ArrowRight,
  ArrowDown,
  ArrowUp,
  Check,
  Compass,
  Info,
  LocateFixed,
  Menu,
  Minus,
  MousePointer2,
  Move3D,
  Plus,
  Rotate3D,
  ShoppingBag,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import * as THREE from "three";

type ViewName = "overview" | "new" | "apparel" | "accessories" | "batteries";
type Department = Exclude<ViewName, "overview">;
type Product = {
  id: string;
  name: string;
  category: string;
  department: Department;
  price: number;
  image: string;
  color: string;
  description: string;
  featured?: boolean;
};
type GarmentKind = "work" | "jersey" | "tee" | "hoodie";

const PRODUCTS: Product[] = [
  { id: "resin", name: "Resin Work Shirt", category: "NEW DROP", department: "apparel", price: 49.95, image: "/products/resin.jpg", color: "#222124", featured: true, description: "A lightweight utility button-up built to move from workbench to weekend." },
  { id: "jersey", name: "Dime F.C. Jersey", category: "APPAREL", department: "apparel", price: 79.95, image: "/products/jersey.jpg", color: "#18181b", featured: true, description: "Match-day energy, everyday cut. Breathable construction with Dime F.C. detailing." },
  { id: "worldwide", name: "Worldwide Tee", category: "APPAREL", department: "apparel", price: 39.95, image: "/products/worldwide.jpg", color: "#1c1b1a", featured: true, description: "A heavyweight cotton tee with a relaxed fit and worldwide artwork." },
  { id: "hoodie", name: "10 Of 10 Hoodie", category: "APPAREL", department: "apparel", price: 89.95, image: "/products/hoodie.jpg", color: "#302e31", featured: true, description: "Premium brushed fleece with a roomy silhouette and tonal Dime finish." },
  { id: "glasses", name: "Ruby Shield Sunglasses", category: "EYEWEAR", department: "accessories", price: 29.95, image: "/products/glasses.jpg", color: "#e24650", description: "Reflective ruby shield lenses with UV protection and a lightweight wraparound frame." },
  { id: "aquamarine", name: "Aquamarine Shield Sunglasses", category: "EYEWEAR", department: "accessories", price: 29.95, image: "/products/aquamarine.jpg", color: "#3fb8d8", description: "A cool gradient-blue shield lens, UV protection, and an easy all-day fit." },
  { id: "blue-light-aviator", name: "Blue Light Aviator Glasses", category: "EYEWEAR", department: "accessories", price: 29.95, image: "/products/blue-light-aviator.webp", color: "#151817", description: "Limited-edition aviators with blue-light filtering lenses, a sculpted double bridge, and a protective hard case." },
  { id: "hat", name: "Signature Snapback", category: "ACCESSORIES", department: "accessories", price: 39.95, image: "/products/hat.jpg", color: "#baa775", description: "Structured six-panel snapback finished with signature rope detail." },
  { id: "bag", name: "Gunmetal Duffle", category: "ACCESSORIES", department: "accessories", price: 399.95, image: "/products/bag.jpg", color: "#77746f", description: "A monogram leather travel bag with gunmetal hardware and generous storage." },
  { id: "battery", name: "Mini 5th Gen. Battery", category: "BATTERIES", department: "batteries", price: 29.95, image: "/products/battery.png", color: "#191919", description: "A compact 400mAh adjustable 510-thread device with five heat settings and USB-C charging." },
];

const VIEWS: Record<ViewName, { position: [number, number, number]; target: [number, number, number]; label: string }> = {
  overview: { position: [2.25, 2.62, 5.08], target: [-0.55, 2.2, -4.6], label: "STORE OVERVIEW" },
  new: { position: [0.25, 2.7, 4.7], target: [0, 2.15, -7.7], label: "THE NEW DROP" },
  apparel: { position: [-1.66, 2.27, -2.8], target: [-5.52, 2.14, -2.8], label: "APPAREL WALL" },
  accessories: { position: [1.15, 2.25, 0.3], target: [4.15, 1.3, -3.15], label: "EYEWEAR & ACCESSORIES" },
  batteries: { position: [1.3, 2.35, -2.1], target: [4.65, 1.55, -6.65], label: "BATTERY LAB" },
};

const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value));
const STORE_MOVEMENT_BOUNDS = new THREE.Box3(
  new THREE.Vector3(-6.05, 0.55, -8.05),
  new THREE.Vector3(6.05, 6.25, 5.15),
);
const STORE_TARGET_BOUNDS = STORE_MOVEMENT_BOUNDS.clone().expandByScalar(4.5);
const FIRST_PERSON_LOOK_DISTANCE = 4;
const FLOOR_TRAVEL_MIN_EYE_HEIGHT = 1.65;
type CameraMoveDirection = "left" | "right" | "forward" | "back" | "up" | "down";

function isFirstPersonLookAction(action: number) {
  const lookActions = [
    CameraControlsImpl.ACTION.ROTATE,
    CameraControlsImpl.ACTION.TOUCH_ROTATE,
    CameraControlsImpl.ACTION.TOUCH_DOLLY_ROTATE,
    CameraControlsImpl.ACTION.TOUCH_ZOOM_ROTATE,
  ];
  return lookActions.some((lookAction) => (action & lookAction) === lookAction);
}

function isEditableKeyboardTarget(target: EventTarget | null) {
  if (!(target instanceof HTMLElement)) return false;
  if (target.closest("textarea, select, [contenteditable='true'], [contenteditable='plaintext-only']")) return true;
  const input = target.closest("input");
  if (!input) return false;
  return !["button", "submit", "reset", "checkbox", "radio", "range", "color", "file", "image"].includes(input.type);
}

function clampCameraTranslation(delta: THREE.Vector3, position: THREE.Vector3) {
  const result = delta.clone();
  (["x", "y", "z"] as const).forEach((axis) => {
    if (result[axis] > 0) {
      result[axis] = Math.min(result[axis], Math.max(0, STORE_MOVEMENT_BOUNDS.max[axis] - position[axis]));
    } else if (result[axis] < 0) {
      result[axis] = Math.max(result[axis], Math.min(0, STORE_MOVEMENT_BOUNDS.min[axis] - position[axis]));
    }
  });
  return result;
}

class ModelBoundary extends Component<{ children: ReactNode; fallback: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}

function ProductHitArea({ size, position = [0, 0, 0], onHoverChange, onSelect }: {
  size: [number, number, number];
  position?: [number, number, number];
  onHoverChange: (hovered: boolean) => void;
  onSelect: () => void;
}) {
  const keepHovered = (event: ThreeEvent<PointerEvent>) => {
    event.stopPropagation();
    onHoverChange(true);
  };

  const releaseHover = (event: ThreeEvent<PointerEvent>) => {
    event.stopPropagation();
    onHoverChange(false);
  };

  return (
    <mesh
      position={position}
      onClick={(event) => { event.stopPropagation(); if (event.delta < 5) onSelect(); }}
      onPointerOver={keepHovered}
      onPointerMove={keepHovered}
      onPointerOut={releaseHover}
    >
      <boxGeometry args={size} />
      <meshBasicMaterial transparent opacity={0} colorWrite={false} depthWrite={false} side={THREE.DoubleSide} />
    </mesh>
  );
}

type FixtureName = "ConcreteCounter" | "ApparelRail" | "EyewearPedestal" | "MerchTable";

function cloneNamedModel(scene: THREE.Group, name: string) {
  const source = scene.getObjectByName(name);
  if (!source) throw new Error(`Missing Blender model node: ${name}`);
  const copy = source.clone(true);
  copy.position.set(0, 0, 0);
  copy.rotation.set(0, 0, 0);
  copy.scale.set(1, 1, 1);
  copy.traverse((object) => {
    if (!(object instanceof THREE.Mesh)) return;
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    const transparentSurface = materials.some((surface) => surface.transparent || surface.opacity < 0.95 || surface.name.toLowerCase().includes("glass"));
    const texturedSurface = materials.some((surface) => surface instanceof THREE.MeshStandardMaterial && Boolean(surface.map));
    const emissiveSurface = materials.some((surface) => surface instanceof THREE.MeshStandardMaterial && surface.emissiveIntensity > 0.3);
    if (!object.geometry.boundingBox) object.geometry.computeBoundingBox();
    const dimensions = object.geometry.boundingBox?.getSize(new THREE.Vector3()) ?? new THREE.Vector3();
    const substantialSurface = Math.max(dimensions.x, dimensions.y, dimensions.z) > 0.14;
    object.castShadow = !transparentSurface && !texturedSurface && !emissiveSurface && substantialSurface;
    object.receiveShadow = !transparentSurface;
  });
  return copy;
}

function BlenderFixture({ name }: { name: FixtureName }) {
  const { scene } = useGLTF("/models/dime-store-fixtures.glb");
  const model = useMemo(() => cloneNamedModel(scene, name), [name, scene]);
  return <primitive object={model} dispose={null} />;
}

function DetailedShieldSunglasses({ productId, lensColor }: { productId: Product["id"]; lensColor: string }) {
  const isAquamarine = productId === "aquamarine";
  const isRuby = productId === "glasses";
  const modelUrl = isAquamarine
    ? "/models/dime-aquamarine-shield-sunglasses.glb?v=aquamarine-v3"
    : isRuby
      ? "/models/dime-ruby-shield-sunglasses.glb?v=ruby-v2"
      : "/models/dime-shield-sunglasses.glb";
  const rootName = isAquamarine ? "AquamarineShieldSunglasses" : isRuby ? "RubyShieldSunglasses" : "ShieldSunglasses";
  const { scene } = useGLTF(modelUrl);
  const model = useMemo(() => {
    const copy = cloneNamedModel(scene, rootName);
    copy.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;
      const sourceMaterials = Array.isArray(object.material) ? object.material : [object.material];
      const materials = sourceMaterials.map((source) => {
        if (isRuby && source.name === "FRAME_RUBY_GRADIENT") {
          return new THREE.MeshPhysicalMaterial({
            name: source.name,
            color: "#ffffff",
            vertexColors: true,
            metalness: 0.04,
            roughness: 0.2,
            clearcoat: 0.9,
            clearcoatRoughness: 0.03,
          });
        }
        if (isRuby && source.name === "RUBY_Dime_Gold_Temple_Mark") {
          return new THREE.MeshStandardMaterial({
            name: source.name,
            color: "#f0b94b",
            emissive: "#3b1b00",
            emissiveIntensity: 0.08,
            metalness: 0.82,
            roughness: 0.24,
          });
        }
        if (!source.name.includes("LENS")) {
          const next = source.clone();
          if (isAquamarine && next instanceof THREE.MeshPhysicalMaterial && (next.transparent || next.transmission > 0)) {
            next.transparent = true;
            next.depthWrite = false;
            next.opacity = Math.min(next.opacity, 0.44);
            next.roughness = Math.min(next.roughness, 0.06);
            next.side = THREE.FrontSide;
            object.renderOrder = 2;
          }
          return next;
        }
        if (isAquamarine) {
          const geometry = object.geometry.clone();
          geometry.computeBoundingBox();
          const bounds = geometry.boundingBox!;
          const size = bounds.getSize(new THREE.Vector3());
          const verticalAxis = size.y >= size.z ? "y" : "z";
          const min = bounds.min[verticalAxis];
          const span = Math.max(0.0001, size[verticalAxis]);
          const positions = geometry.getAttribute("position");
          const colors = new Float32Array(positions.count * 3);
          const blush = new THREE.Color("#f1aeb2");
          const transition = new THREE.Color("#e4e7ef");
          const aquamarine = new THREE.Color("#91d0ef");
          const sample = new THREE.Color();
          for (let index = 0; index < positions.count; index += 1) {
            const value = verticalAxis === "y" ? positions.getY(index) : positions.getZ(index);
            const height = THREE.MathUtils.clamp((value - min) / span, 0, 1);
            if (height < 0.42) sample.lerpColors(blush, transition, height / 0.42);
            else sample.lerpColors(transition, aquamarine, (height - 0.42) / 0.58);
            colors[index * 3] = sample.r;
            colors[index * 3 + 1] = sample.g;
            colors[index * 3 + 2] = sample.b;
          }
          geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));
          object.geometry = geometry;
          object.renderOrder = 3;
          return new THREE.MeshPhysicalMaterial({
            name: source.name,
            color: "#ffffff",
            vertexColors: true,
            metalness: 0,
            roughness: 0.035,
            transmission: 0.88,
            thickness: 0.022,
            ior: 1.49,
            attenuationColor: new THREE.Color("#d8edf3"),
            attenuationDistance: 1.4,
            transparent: true,
            opacity: 1,
            clearcoat: 1,
            clearcoatRoughness: 0.025,
            side: THREE.FrontSide,
            depthWrite: false,
          });
        }
        if (isRuby && source.name === "LENS_RUBY_MIRROR") {
          object.renderOrder = 3;
          return new THREE.MeshPhysicalMaterial({
            name: source.name,
            color: "#ffffff",
            vertexColors: true,
            metalness: 0.16,
            roughness: 0.035,
            transmission: 0.08,
            thickness: 0.014,
            ior: 1.5,
            transparent: true,
            opacity: 0.96,
            clearcoat: 1,
            clearcoatRoughness: 0.025,
            side: THREE.FrontSide,
            depthWrite: false,
          });
        }
        return new THREE.MeshPhysicalMaterial({
          name: source.name,
          color: lensColor,
          metalness: 0.34,
          roughness: 0.055,
          transmission: 0.23,
          thickness: 0.04,
          ior: 1.48,
          transparent: true,
          opacity: 0.84,
          clearcoat: 1,
          clearcoatRoughness: 0.035,
          side: THREE.DoubleSide,
        });
      });
      object.material = Array.isArray(object.material) ? materials : materials[0];
      object.castShadow = !sourceMaterials.some((surface) => surface.name.includes("LENS") || surface.name.toLowerCase().includes("glass"));
      object.receiveShadow = object.castShadow;
    });
    return copy;
  }, [isAquamarine, isRuby, lensColor, rootName, scene]);
  return <primitive object={model} dispose={null} />;
}

function DetailedBatteryProduct() {
  const { scene } = useGLTF("/models/dime-battery-product.glb?v=mini5-button-fix");
  const model = useMemo(() => cloneNamedModel(scene, "BatteryProduct"), [scene]);
  return <primitive object={model} dispose={null} />;
}

// Coordinates are normalized against Dime's square catalog photos.
function Print({ kind, back }: { kind: GarmentKind; back: boolean }) {
  const file = kind === "tee" ? (back ? "worldwide-back" : "worldwide-front") : kind === "jersey" ? "jersey-front" : kind;
  const photo = useTexture("/products/" + file + ".jpg");
  const print = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 768;
    canvas.height = 1024;
    const ctx = canvas.getContext("2d")!;
    const image = photo.image as HTMLImageElement;
    const patch = (x:number,y:number,w:number,h:number,u:number,v:number,width:number,height:number) => {
      ctx.drawImage(image, x*image.width,y*image.height,w*image.width,h*image.height,u*768,v*1024,width*768,height*1024);
    };
    if (kind === "jersey") {
      patch(.15,.245,.18,.17,.1,.19,.19,.135);
      patch(.61,.205,.218,.25,.65,.16,.225,.192);
      patch(.14,.51,.706,.22,.07,.39,.86,.219);
    } else if (kind === "tee" && !back) patch(.433,.278,.215,.255,.657,.205,.184,.147);
    else if (kind === "tee") patch(.148,.355,.57,.638,.10,.175,.8,.68);
    else patch(.208,.197,.549,.713,.066,.17,.868,.753);
    const pixels = ctx.getImageData(0,0,768,1024);
    const data = pixels.data;
    for(let i=0;i<data.length;i+=4) {
      const light = Math.max(data[i],data[i+1],data[i+2]);
      const threshold = kind === "hoodie" ? 47 : 35;
      data[i+3] = Math.min(data[i+3], Math.max(0,(light-threshold)*7));
      const gain = kind === "hoodie" ? 1.36 : kind === "jersey" ? 1.75 : 1.1;
      for(let j=0;j<3;j++) data[i+j] *= gain;
    }
    ctx.putImageData(pixels,0,0);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = 8;
    return texture;
  },[photo,kind,back]);
  useEffect(()=>()=>print.dispose(),[print]);
  return <meshStandardMaterial map={print} transparent depthWrite={false} roughness={0.86} />;
}

function Cloth({kind, back, color}: {kind:GarmentKind; back:boolean; color:string}) {
  const hoodie = kind === "hoodie";
  const geometry = useMemo(()=>{
    const cloth = new THREE.PlaneGeometry(1,1,56,48);
    const p = cloth.attributes.position;
    for(let i=0;i<p.count;i++){
      const u=p.getX(i)*2, v=.5-p.getY(i);
      const x=u*(.255-.018*Math.sin(v*3.8));
      const y=.36-v*.746-.058*Math.abs(u)*(1-v)+.006*Math.sin(10*u)*v;
      const z=.052+.019*(1-u*u)+(.007+.009*v)*Math.sin(13*u+v*1.6)+.005*Math.cos(22*u-v*3);
      p.setXYZ(i,x,y,z);
    }
    cloth.computeVertexNormals();
    return cloth;
  },[]);
  useEffect(()=>()=>geometry.dispose(),[geometry]);
  const ink = kind==="tee" || (kind==="jersey" && !back) || (hoodie && back);
  return <group rotation={[0, Math.PI/2, 0]}>
    <RoundedBox args={[.476,.703,.065]} radius={.047} position={[0,-.036,0]} castShadow><meshStandardMaterial color={color} /></RoundedBox>
    <mesh geometry={geometry} castShadow receiveShadow><meshStandardMaterial color={color} roughness={.91} side={THREE.DoubleSide}/></mesh>
    {ink && <ModelBoundary fallback={null}><Suspense fallback={null}><mesh geometry={geometry} position={[0,0,.0015]}><Print kind={kind} back={back}/></mesh></Suspense></ModelBoundary>}
    {[-1,1].map(s=><group key={s} position={[s*.214,.268,0]} rotation={[0,0,s*(hoodie ? .19 : 1.05)]}>
      <RoundedBox args={[.178,hoodie ? .65 : .221,.101]} radius={.035} position={[0,hoodie?-.29:-.092,0]} castShadow><meshStandardMaterial color={color} roughness={.93}/></RoundedBox>
      <RoundedBox args={[.177,.025,.103]} radius={.012} position={[0,hoodie?-.606:-.19,0]}><meshStandardMaterial color={kind==="jersey"?"#eeeae1":color}/></RoundedBox>
    </group>)}
    {kind === "jersey" ? [-1,1].map(s=><RoundedBox key={s} args={[.019,.121,.014]} radius={.006} position={[s*.043,.32,.084]} rotation={[0,0,-s*.88]}><meshStandardMaterial color="#f5f4ef"/></RoundedBox>) : <mesh position={[0,.345,.076]} scale={[1,.52,1]}><torusGeometry args={[.078,.013,10,40]}/><meshStandardMaterial color={"#101012"}/></mesh>}
    {hoodie && <mesh position={[0,.336,back ? .079 : -.045]} scale={[.137,.104,.066]} castShadow><sphereGeometry args={[1,32,20]}/><meshStandardMaterial color={color} roughness={1}/></mesh>}
    {kind==="work" && <>
      <RoundedBox args={[.024,.69,.012]} radius={.005} position={[0,-.013,.08]}><meshStandardMaterial color="#272628"/></RoundedBox>
      {Array.from({length:6},(_,i)=><mesh key={i} position={[0,.246-i*.109,.091]}><sphereGeometry args={[.009,16,10]}/><meshStandardMaterial color="#3b3937" metalness={.42}/></mesh>)}
      {[-1,1].map(s=><group key={s}>
        <RoundedBox args={[.16,.145,.014]} radius={.007} position={[s*.127,.093,.086]}><meshStandardMaterial color="#252427"/></RoundedBox>
        <RoundedBox args={[.165,.049,.015]} radius={.006} position={[s*.127,.144,.097]}><meshStandardMaterial color="#302f32"/></RoundedBox>
        <mesh position={[s*.127,.138,.108]}><sphereGeometry args={[.009]}/><meshStandardMaterial color="#141316"/></mesh>
        <RoundedBox args={[.084,.115,.024]} radius={.01} rotation={[0,0,s*.53]} position={[s*.071,.313,.082]}><meshStandardMaterial color="#343337"/></RoundedBox>
      </group>)}
    </>}
    <mesh position={[0,.417,0]}><torusGeometry args={[.054,.006,8,28,Math.PI*1.45]}/><meshStandardMaterial color="#736e66" metalness={.7}/></mesh>
    <mesh position={[0,.361,0]}><cylinderGeometry args={[.006,.006,.112]}/><meshStandardMaterial color="#736e66" metalness={.7}/></mesh>
  </group>;
}

function ProductFrame({ product, position, rotation = [0, 0, 0], size = [1.87, 2.5], onSelect }: {
  product: Product;
  position: [number, number, number];
  rotation?: [number, number, number];
  size?: [number, number];
  onSelect: (product: Product) => void;
}) {
  const texture = useTexture(product.image);
  const group = useRef<THREE.Group>(null);
  const [hovered, setHovered] = useState(false);
  useCursor(hovered);
  texture.colorSpace = THREE.SRGBColorSpace;

  useFrame((state, delta) => {
    if (!group.current) return;
    group.current.position.z = THREE.MathUtils.damp(group.current.position.z, hovered ? 0.12 : 0, 8, delta);
    group.current.rotation.y = THREE.MathUtils.damp(group.current.rotation.y, hovered ? Math.sin(state.clock.elapsedTime * 2) * 0.035 : 0, 7, delta);
  });

  return (
    <group position={position} rotation={rotation}>
      <ProductHitArea size={[size[0] + 0.22, size[1] + 0.22, 0.4]} position={[0, 0, 0.08]} onHoverChange={setHovered} onSelect={() => onSelect(product)} />
      <group ref={group}>
        <mesh position={[0, 0, -0.055]} castShadow>
          <boxGeometry args={[size[0] + 0.16, size[1] + 0.17, 0.12]} />
          <meshStandardMaterial color={hovered ? "#d7ff3f" : "#171714"} roughness={0.48} />
        </mesh>
        <mesh position={[0, 0, 0.03]}>
          <planeGeometry args={size} />
          <meshBasicMaterial map={texture} toneMapped={false} />
        </mesh>
        <Html position={[-size[0] / 2, -size[1] / 2 - 0.2, 0.1]} transform distanceFactor={4.2} style={{ pointerEvents: "none" }}>
          <div className="frame-label"><b>{product.name}</b><span>${product.price.toFixed(2)}</span></div>
        </Html>
      </group>
    </group>
  );
}

function CeilingFan({ position, speed = 1 }: { position: [number, number, number]; speed?: number }) {
  const blades = useRef<THREE.Group>(null);
  useFrame((_, delta) => { if (blades.current) blades.current.rotation.y += delta * speed; });
  return (
    <group position={position}>
      <mesh position={[0, 0.2, 0]}><cylinderGeometry args={[0.06, 0.06, 0.45, 10]} /><meshStandardMaterial color="#343635" metalness={0.75} /></mesh>
      <group ref={blades}>
        <mesh><cylinderGeometry args={[0.17, 0.2, 0.16, 16]} /><meshStandardMaterial color="#555957" metalness={0.8} /></mesh>
        {[0, 1, 2, 3].map((i) => <mesh key={i} rotation={[0, i * Math.PI / 2, 0]} position={[Math.sin(i * Math.PI / 2) * 0.65, 0, Math.cos(i * Math.PI / 2) * 0.65]}>
          <boxGeometry args={[0.2, 0.035, 1.05]} /><meshStandardMaterial color="#4a4d4b" roughness={0.38} metalness={0.5} />
        </mesh>)}
      </group>
    </group>
  );
}

function ConcreteCounter() {
  return (
    <group position={[-3.65, 0, -1.05]}>
      <ModelBoundary fallback={<RoundedBox args={[4.35, 1.38, 1.62]} radius={0.06} smoothness={4} position={[0, 0.7, 0]} castShadow><meshStandardMaterial color="#aaa398" roughness={0.58} /></RoundedBox>}>
        <Suspense fallback={<RoundedBox args={[4.35, 1.38, 1.62]} radius={0.06} smoothness={4} position={[0, 0.7, 0]} castShadow><meshStandardMaterial color="#aaa398" roughness={0.58} /></RoundedBox>}>
          <BlenderFixture name="ConcreteCounter" />
        </Suspense>
      </ModelBoundary>
      <pointLight position={[0, 0.24, 0.95]} color="#d7ff3f" intensity={0.85} distance={3.2} />
    </group>
  );
}

function Garment({ product, back, position, phase, kind, onSelect }: {
  product: Product;
  back: boolean;
  position: [number, number, number];
  phase: number;
  kind: GarmentKind;
  onSelect: (product: Product) => void;
}) {
  const garment = useRef<THREE.Group>(null);
  const [hovered, setHovered] = useState(false);
  useCursor(hovered);
  useFrame((state, delta) => {
    if (!garment.current) return;
    const time = state.clock.elapsedTime;
    const breeze = Math.sin(time * 1.45 + phase) + 0.38 * Math.sin(time * 2.3 + phase * 3);
    const hoverTilt = breeze * (hovered ? 0.033 : 0.009);
    garment.current.rotation.x = THREE.MathUtils.damp(garment.current.rotation.x, hoverTilt, 8, delta);
    garment.current.position.x = THREE.MathUtils.damp(garment.current.position.x, hovered ? 0.12 : 0, 8, delta);
    const scale = THREE.MathUtils.damp(garment.current.scale.x, hovered ? 1.045 : 1, 9, delta);
    garment.current.scale.setScalar(scale);
  });
  return (
    <group position={position}>
      <ProductHitArea size={[0.52, 1.1, 0.82]} position={[0.06, 0, 0]} onHoverChange={setHovered} onSelect={() => onSelect(product)} />
      <group ref={garment}>
        <Cloth kind={kind} back={back} color={product.color} />
        {hovered && <Html position={[0.38, 0.56, 0]} center distanceFactor={6.8} style={{ pointerEvents: "none" }}><div className="hero-tag active"><span>{back ? "BACK" : "FRONT"}</span><b>{product.name}</b><small>${product.price.toFixed(2)} · CLICK TO VIEW</small></div></Html>}
      </group>
    </group>
  );
}

function ApparelRack({ z, products, onSelect }: { z: number; products: Product[]; onSelect: (product: Product) => void }) {
  const kinds: Record<string, GarmentKind> = { resin:"work", jersey:"jersey", worldwide:"tee", hoodie:"hoodie" };
  return (
    <group position={[-5.52, 0, z]}>
      <ModelBoundary fallback={<mesh position={[0, 2.64, 0]} rotation={[Math.PI / 2, 0, 0]} castShadow><cylinderGeometry args={[0.035, 0.035, 3.65, 12]} /><meshStandardMaterial color="#262523" metalness={0.75} roughness={0.26} /></mesh>}>
        <Suspense fallback={<mesh position={[0, 2.64, 0]} rotation={[Math.PI / 2, 0, 0]} castShadow><cylinderGeometry args={[0.035, 0.035, 3.65, 12]} /><meshStandardMaterial color="#262523" metalness={0.75} roughness={0.26} /></mesh>}>
          <BlenderFixture name="ApparelRail" />
        </Suspense>
      </ModelBoundary>
      {products.map((product, index) => <Garment key={product.id} product={product} back={(product.id==="hoodie" && z > -5) || (product.id==="worldwide" && z < -5)} kind={kinds[product.id]} phase={index * 0.9} position={[0, 2.18, (index - 1.5) * 0.87]} onSelect={onSelect} />)}
    </group>
  );
}

function SunglassesDisplay({ product, position, lensColor, onSelect }: { product: Product; position: [number, number, number]; lensColor: string; onSelect: (product: Product) => void }) {
  const glasses = useRef<THREE.Group>(null);
  const pulse = useRef<THREE.Mesh>(null);
  const isAquamarine = product.id === "aquamarine";
  const isRuby = product.id === "glasses";
  const displayHeight = isAquamarine ? 1.64 : isRuby ? 1.65 : 1.48;
  const [hovered, setHovered] = useState(false);
  useCursor(hovered);
  useFrame((state, delta) => {
    if (glasses.current) {
      const t = state.clock.elapsedTime;
      const yaw = (isAquamarine ? -0.87 : -0.67) + Math.sin(t * 0.48 + position[0]) * 0.105;
      const facing = Math.atan2(state.camera.position.x - position[0], state.camera.position.z - position[2]);
      const current = glasses.current.rotation;
      const offset = (hovered ? facing : yaw) - current.y;
      current.y += Math.atan2(Math.sin(offset), Math.cos(offset)) * (1 - Math.exp(-5 * delta));
      current.x = THREE.MathUtils.damp(current.x, hovered ? -0.12 : 0, 6, delta);
      glasses.current.position.y = THREE.MathUtils.damp(glasses.current.position.y, displayHeight + (hovered ? 0.09 : 0), 7, delta);
    }
    if (pulse.current) {
      const halo = pulse.current.material as THREE.MeshBasicMaterial;
      halo.opacity = THREE.MathUtils.damp(halo.opacity, hovered ? 0.38 : 0.045, 5, delta);
    }
  });
  return (
    <group position={position}>
      <ProductHitArea size={[1.7, 0.72, 1.08]} position={[0, displayHeight + 0.03, 0]} onHoverChange={setHovered} onSelect={() => onSelect(product)} />
      <ModelBoundary fallback={<mesh position={[0, 0.62, 0]} castShadow><cylinderGeometry args={[0.72, 0.84, 1.24, 40]} /><meshStandardMaterial color="#bdb8ae" roughness={0.62} /></mesh>}>
        <Suspense fallback={<mesh position={[0, 0.62, 0]} castShadow><cylinderGeometry args={[0.72, 0.84, 1.24, 40]} /><meshStandardMaterial color="#bdb8ae" roughness={0.62} /></mesh>}>
          <BlenderFixture name="EyewearPedestal" />
        </Suspense>
      </ModelBoundary>
      <mesh ref={pulse} position={[0, 1.29, 0]} rotation={[-Math.PI / 2, 0, 0]}><ringGeometry args={[0.42, 0.47, 48]} /><meshBasicMaterial color={lensColor} transparent opacity={isAquamarine ? 0.14 : isRuby ? 0.16 : 0.35} depthWrite={false} /></mesh>
      <group ref={glasses} position={[0, displayHeight, 0]}>
        <ModelBoundary fallback={<RoundedBox args={[1.15, 0.43, 0.09]} radius={0.16} smoothness={5} castShadow><meshPhysicalMaterial color={lensColor} metalness={0.28} roughness={0.08} transmission={0.18} transparent opacity={0.86} clearcoat={1} /></RoundedBox>}>
          <Suspense fallback={<RoundedBox args={[1.15, 0.43, 0.09]} radius={0.16} smoothness={5} castShadow><meshPhysicalMaterial color={lensColor} metalness={0.28} roughness={0.08} transmission={0.18} transparent opacity={0.86} clearcoat={1} /></RoundedBox>}>
            <DetailedShieldSunglasses productId={product.id} lensColor={lensColor} />
          </Suspense>
        </ModelBoundary>
      </group>
      {hovered && <Html position={[0, isRuby ? 2.1 : 2.03, 0]} center distanceFactor={7} style={{ pointerEvents: "none" }}><div className="hero-tag active"><span>TRY THE</span><b>{product.name}</b><small>${product.price.toFixed(2)} · CLICK TO VIEW</small></div></Html>}
      <spotLight position={[0, 3.2, 1]} target-position={[0, isAquamarine || isRuby ? displayHeight : 1.2, 0]} color={isAquamarine ? "#eef8ff" : isRuby ? "#fff1e7" : lensColor} intensity={isAquamarine ? 1.05 : isRuby ? 1.25 : 3.4} angle={0.34} penumbra={0.8} distance={5} />
    </group>
  );
}

function AviatorFallback() {
  return (
    <group scale={0.95}>
      {[-0.31, 0.31].map((x) => <group key={x} position={[x, 0, 0]} scale={[1.16, 0.82, 1]}>
        <mesh><torusGeometry args={[0.25, 0.035, 12, 38]} /><meshStandardMaterial color="#171918" metalness={0.72} roughness={0.2} /></mesh>
        <mesh position={[0, 0, -0.012]}><circleGeometry args={[0.22, 38]} /><meshPhysicalMaterial color="#a7d9e8" transparent opacity={0.34} transmission={0.55} roughness={0.08} /></mesh>
      </group>)}
      <mesh position={[0, 0.02, 0]}><boxGeometry args={[0.18, 0.035, 0.035]} /><meshStandardMaterial color="#171918" metalness={0.72} /></mesh>
      <mesh position={[-0.57, 0.02, -0.27]} rotation={[0, -0.23, 0]}><boxGeometry args={[0.035, 0.035, 0.6]} /><meshStandardMaterial color="#171918" /></mesh>
      <mesh position={[0.57, 0.02, -0.27]} rotation={[0, 0.23, 0]}><boxGeometry args={[0.035, 0.035, 0.6]} /><meshStandardMaterial color="#171918" /></mesh>
    </group>
  );
}

function DetailedAviators() {
  const { scene } = useGLTF("/models/aviator-khronos.glb");
  const model = useMemo(() => {
    const copy = scene.clone(true);
    const frame = new THREE.MeshStandardMaterial({ color: "#111412", metalness: 0.78, roughness: 0.18 });
    const lenses = new THREE.MeshPhysicalMaterial({ color: "#a9dded", metalness: 0.05, roughness: 0.06, transmission: 0.64, ior: 1.46, thickness: 0.012, clearcoat: 1, clearcoatRoughness: 0.04 });
    const nosePads = new THREE.MeshPhysicalMaterial({ color: "#eef8f4", roughness: 0.12, transmission: 0.76, ior: 1.42, thickness: 0.008 });
    copy.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;
      const name = object.name.toLowerCase();
      object.material = name.includes("lens") ? lenses : name.includes("nose") ? nosePads : frame;
      object.castShadow = !name.includes("lens");
      object.receiveShadow = true;
    });
    return copy;
  }, [scene]);
  return <primitive object={model} />;
}

function AviatorDisplay({ product, position, onSelect }: { product: Product; position: [number, number, number]; onSelect: (product: Product) => void }) {
  const model = useRef<THREE.Group>(null);
  const [hovered, setHovered] = useState(false);
  useCursor(hovered);
  useFrame((state, delta) => {
    if (!model.current) return;
    model.current.rotation.y = THREE.MathUtils.damp(model.current.rotation.y, hovered ? -0.3 : -0.58 + Math.sin(state.clock.elapsedTime * 0.52) * 0.2, 5, delta);
    model.current.position.y = THREE.MathUtils.damp(model.current.position.y, hovered ? 1.65 : 1.55, 7, delta);
  });
  return (
    <group position={position}>
      <ProductHitArea size={[1.5, 0.72, 0.9]} position={[0, 1.58, 0]} onHoverChange={setHovered} onSelect={() => onSelect(product)} />
      <RoundedBox args={[1.55, 0.72, 1.05]} radius={0.08} smoothness={4} position={[0, 0.36, 0]} castShadow><meshStandardMaterial color="#242522" metalness={0.42} roughness={0.34} /></RoundedBox>
      <mesh position={[0, 0.75, 0]}><boxGeometry args={[1.38, 0.05, 0.88]} /><meshStandardMaterial color="#d7ff3f" emissive="#a7d12d" emissiveIntensity={0.45} /></mesh>
      <group ref={model} position={[0, 1.55, 0]}>
        <ModelBoundary fallback={<AviatorFallback />}>
          <Suspense fallback={<AviatorFallback />}>
            <group scale={7.2} rotation={[0, Math.PI, 0]}><Center><DetailedAviators /></Center></group>
          </Suspense>
        </ModelBoundary>
      </group>
      {hovered && <Html position={[0, 2.18, 0]} center distanceFactor={7} style={{ pointerEvents: "none" }}><div className="hero-tag active"><span>NEW · TRUE 3D MODEL</span><b>{product.name}</b><small>${product.price.toFixed(2)} · CLICK TO VIEW</small></div></Html>}
      <spotLight position={[0, 3.4, 1.1]} target-position={[0, 1.45, 0]} color="#b9ebff" intensity={3.1} angle={0.34} penumbra={0.85} distance={5} />
    </group>
  );
}

function SnapbackFallback({ color }: { color: string }) {
  return (
    <group>
      <mesh castShadow><sphereGeometry args={[0.34, 28, 16, 0, Math.PI * 2, 0, Math.PI / 2]} /><meshStandardMaterial color={color} roughness={0.48} /></mesh>
      <RoundedBox args={[0.44, 0.045, 0.34]} radius={0.08} smoothness={4} position={[-0.32, -0.02, 0]} castShadow><meshStandardMaterial color={color} roughness={0.42} /></RoundedBox>
      <RoundedBox args={[0.012, 0.1, 0.18]} radius={0.018} smoothness={2} position={[-0.328, 0.08, 0]}><meshStandardMaterial color="#d7ff3f" roughness={0.55} /></RoundedBox>
    </group>
  );
}

function DetailedSnapback({ color }: { color: string }) {
  const { scene } = useGLTF("/models/snapback-hat.glb");
  const model = useMemo(() => {
    const copy = scene.clone(true);
    const fabric = new THREE.MeshPhysicalMaterial({ color, roughness: 0.44, metalness: 0.03, clearcoat: 0.28, clearcoatRoughness: 0.64 });
    copy.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;
      object.material = fabric;
      object.castShadow = true;
      object.receiveShadow = true;
    });
    return copy;
  }, [color, scene]);
  return <primitive object={model} />;
}

function SnapbackDisplay({ product, position, onSelect }: { product: Product; position: [number, number, number]; onSelect: (product: Product) => void }) {
  const model = useRef<THREE.Group>(null);
  const [hovered, setHovered] = useState(false);
  useCursor(hovered);
  useFrame((_, delta) => {
    if (!model.current) return;
    model.current.rotation.y = THREE.MathUtils.damp(model.current.rotation.y, hovered ? -0.14 : 0, 7, delta);
    model.current.position.y = THREE.MathUtils.damp(model.current.position.y, hovered ? 0.3 : 0.23, 8, delta);
  });
  return (
    <group position={position}>
      <ProductHitArea size={[1.06, 0.72, 1.24]} position={[0, 0.3, 0]} onHoverChange={setHovered} onSelect={() => onSelect(product)} />
      <RoundedBox args={[0.82, 0.09, 1.22]} radius={0.035} smoothness={3} castShadow><meshStandardMaterial color="#242622" metalness={0.5} roughness={0.34} /></RoundedBox>
      <mesh position={[-0.4, 0.015, 0]}><boxGeometry args={[0.025, 0.035, 1.12]} /><meshStandardMaterial color="#d7ff3f" emissive="#a7ce32" emissiveIntensity={0.48} /></mesh>
      <group ref={model} position={[0, 0.23, 0]}>
        <ModelBoundary fallback={<SnapbackFallback color="#171919" />}>
          <Suspense fallback={<SnapbackFallback color="#171919" />}>
            <group scale={0.11}><Center><DetailedSnapback color="#171919" /></Center></group>
          </Suspense>
        </ModelBoundary>
        <RoundedBox args={[0.012, 0.11, 0.21]} radius={0.018} smoothness={2} position={[-0.3, 0.055, 0]}><meshStandardMaterial color="#d7ff3f" roughness={0.58} /></RoundedBox>
      </group>
      {hovered && <Html position={[-0.44, 0.78, 0]} center distanceFactor={6.5} style={{ pointerEvents: "none" }}><div className="hero-tag dark active"><span>SCULPTED HEADWEAR</span><b>{product.name}</b><small>${product.price.toFixed(2)} · CLICK TO VIEW</small></div></Html>}
      <spotLight position={[-1.6, 1.7, 0]} target-position={[0, 0.25, 0]} color="#e6f4ff" intensity={1.45} angle={0.42} penumbra={0.8} distance={4} />
    </group>
  );
}

function DuffleFallback() {
  return (
    <group>
      <RoundedBox args={[1.15, 0.56, 0.56]} radius={0.12} smoothness={4} castShadow><meshStandardMaterial color="#5e615f" roughness={0.48} metalness={0.12} /></RoundedBox>
      {[-0.32, 0.32].map((x) => <mesh key={x} position={[x, 0.31, 0]} rotation={[Math.PI / 2, 0, 0]}><torusGeometry args={[0.21, 0.035, 8, 24, Math.PI]} /><meshStandardMaterial color="#171817" roughness={0.35} /></mesh>)}
    </group>
  );
}

function DetailedDuffle() {
  const { scene } = useGLTF("/models/duffel-bag.glb");
  const model = useMemo(() => {
    const copy = scene.clone(true);
    const leather = new THREE.MeshStandardMaterial({ color: "#626663", roughness: 0.42, metalness: 0.12 });
    const trim = new THREE.MeshStandardMaterial({ color: "#161817", roughness: 0.32, metalness: 0.24 });
    const hardware = new THREE.MeshStandardMaterial({ color: "#8c918e", roughness: 0.18, metalness: 0.86 });
    copy.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;
      const source = Array.isArray(object.material) ? object.material[0] : object.material;
      const name = `${object.name} ${source?.name ?? ""}`.toLowerCase();
      object.material = name.includes("gold") || name.includes("zip") ? hardware : name.includes("black") || name.includes("strap") || name.includes("handle") ? trim : leather;
      object.castShadow = true;
      object.receiveShadow = true;
    });
    return copy;
  }, [scene]);
  return <primitive object={model} />;
}

function DuffleDisplay({ product, position, onSelect }: { product: Product; position: [number, number, number]; onSelect: (product: Product) => void }) {
  const model = useRef<THREE.Group>(null);
  const [hovered, setHovered] = useState(false);
  useCursor(hovered);
  useFrame((_, delta) => {
    if (!model.current) return;
    model.current.rotation.y = THREE.MathUtils.damp(model.current.rotation.y, hovered ? -0.22 : 0, 7, delta);
    model.current.position.y = THREE.MathUtils.damp(model.current.position.y, hovered ? 0.12 : 0, 7, delta);
  });
  return (
    <group position={position} rotation={[0, -Math.PI / 2, 0]}>
      <ProductHitArea size={[1.68, 0.86, 0.84]} position={[0, 0.04, 0]} onHoverChange={setHovered} onSelect={() => onSelect(product)} />
      <RoundedBox args={[1.65, 0.11, 0.9]} radius={0.035} smoothness={3} position={[0, -0.5, 0]} castShadow><meshStandardMaterial color="#1d1f1d" metalness={0.6} roughness={0.3} /></RoundedBox>
      <mesh position={[0, -0.58, 0]}><boxGeometry args={[1.82, 0.035, 1.02]} /><meshStandardMaterial color="#d7ff3f" emissive="#afdb33" emissiveIntensity={0.36} /></mesh>
      <group ref={model}>
        <ModelBoundary fallback={<DuffleFallback />}>
          <Suspense fallback={<DuffleFallback />}>
            <group scale={0.25}><Center><DetailedDuffle /></Center></group>
          </Suspense>
        </ModelBoundary>
      </group>
      {hovered && <Html position={[0, -0.88, 0]} center distanceFactor={6.2} style={{ pointerEvents: "none" }}><div className="hero-tag dark active"><span>SCULPTED DISPLAY</span><b>{product.name}</b><small>${product.price.toFixed(2)} · CLICK TO VIEW</small></div></Html>}
    </group>
  );
}

function BatteryFallback() {
  return (
    <group>
      <RoundedBox args={[0.44, 1.19, 0.36]} radius={0.018} smoothness={3} position={[0.22, 0.615, 0]} castShadow><meshStandardMaterial color="#eff2ef" roughness={0.4} /></RoundedBox>
      <mesh position={[-0.15, 0.415, 0]} castShadow><cylinderGeometry args={[0.095, 0.095, 0.78, 48]} /><meshPhysicalMaterial color="#101211" roughness={0.22} metalness={0.68} clearcoat={0.72} /></mesh>
      {[0.038, 0.792].map((y) => <mesh key={y} position={[-0.15, y, 0]}><cylinderGeometry args={[0.097, 0.097, 0.026, 48]} /><meshStandardMaterial color="#d9941b" roughness={0.18} metalness={0.96} /></mesh>)}
      <mesh position={[-0.15, 0.61, 0.103]} rotation={[Math.PI / 2, 0, 0]}><cylinderGeometry args={[0.068, 0.068, 0.025, 40]} /><meshStandardMaterial color="#d9941b" roughness={0.18} metalness={0.96} /></mesh>
    </group>
  );
}

function BatteryLab({ product, onSelect }: { product: Product; onSelect: (product: Product) => void }) {
  const device = useRef<THREE.Group>(null);
  const [hovered, setHovered] = useState(false);
  useCursor(hovered);
  useFrame((state, delta) => {
    if (!device.current) return;
    const heroAngle = -0.6 + Math.sin(state.clock.elapsedTime * 0.42) * (hovered ? 0.12 : 0.055);
    device.current.rotation.y = THREE.MathUtils.damp(device.current.rotation.y, heroAngle, 5.5, delta);
    device.current.rotation.z = THREE.MathUtils.damp(device.current.rotation.z, 0, 7, delta);
    device.current.position.y = THREE.MathUtils.damp(device.current.position.y, hovered ? 1.22 : 1.17, 7, delta);
  });
  return (
    <group position={[4.72, 0, -6.5]}>
      <ProductHitArea size={[1.58, 1.48, 0.92]} position={[0, 1.45, 0]} onHoverChange={setHovered} onSelect={() => onSelect(product)} />
      <RoundedBox args={[1.86, 0.94, 1.05]} radius={0.07} smoothness={4} position={[0, 0.48, 0]} castShadow><meshPhysicalMaterial color="#c7c2b9" roughness={0.3} metalness={0.12} /></RoundedBox>
      <RoundedBox args={[1.66, 1.38, 0.9]} radius={0.055} smoothness={4} position={[0, 1.58, 0]}><meshPhysicalMaterial color="#d9e1de" transparent opacity={0.11} roughness={0.025} transmission={0.92} thickness={0.018} depthWrite={false} /></RoundedBox>
      <group ref={device} position={[0, 1.17, 0]} rotation={[0, -0.6, 0]}>
        <ModelBoundary fallback={<BatteryFallback />}>
          <Suspense fallback={<BatteryFallback />}>
            <DetailedBatteryProduct />
          </Suspense>
        </ModelBoundary>
      </group>
      {hovered && <Html position={[0, 2.55, 0]} center distanceFactor={7} style={{ pointerEvents: "none" }}><div className="hero-tag dark active"><span>400mAh · UNIVERSAL 510</span><b>MINI 5TH GEN.</b><small>CLICK TO EXPLORE</small></div></Html>}
    </group>
  );
}

function SkateboardFallback({ color }: { color: string }) {
  return <RoundedBox args={[0.28, 0.1, 0.7]} radius={0.12} smoothness={4} castShadow><meshStandardMaterial color={color} roughness={0.46} /></RoundedBox>;
}

function DetailedSkateboard({ color }: { color: string }) {
  const { scene } = useGLTF("/models/skateboard.glb");
  const model = useMemo(() => {
    const copy = scene.clone(true);
    copy.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;
      const source = Array.isArray(object.material) ? object.material[0] : object.material;
      if (source instanceof THREE.MeshStandardMaterial) {
        const material = source.clone();
        material.color.lerp(new THREE.Color(color), 0.62);
        material.roughness = 0.48;
        object.material = material;
      }
      object.castShadow = true;
      object.receiveShadow = true;
    });
    return copy;
  }, [color, scene]);
  return <primitive object={model} />;
}

function ArtDeckWall() {
  const colors = ["#ce5049", "#f1d459", "#63a98f", "#d6e0dc", "#d8699c", "#546a9d", "#d68b48", "#272a29"];
  return (
    <group position={[-6.25, 3.75, -6.55]} rotation={[0, Math.PI / 2, 0]}>
      {colors.map((color, index) => <group key={color} position={[(index % 4 - 1.5) * 0.66, index < 4 ? 0.62 : -1.1, 0]}>
        <group rotation={[Math.PI / 2, 0, index % 2 ? Math.PI : 0]} scale={1.92}>
          <ModelBoundary fallback={<SkateboardFallback color={color} />}>
            <Suspense fallback={<SkateboardFallback color={color} />}><Center><DetailedSkateboard color={color} /></Center></Suspense>
          </ModelBoundary>
        </group>
        <mesh position={[0, 0, -0.08]}><boxGeometry args={[0.52, 1.47, 0.035]} /><meshStandardMaterial color="#161714" roughness={0.72} /></mesh>
      </group>)}
    </group>
  );
}

type Finish = "wood_table_001" | "concrete_floor_02" | "plastered_wall_02";

function ScannedFinish({ name }: { name: Finish }) {
  const [map, normalMap, roughnessMap] = useTexture(["diff", "nor_gl", "rough"].map(kind => `/environment/${name}_${kind}.jpg`));
  const wood = name === "wood_table_001";
  const floor = name === "concrete_floor_02";
  useEffect(() => {
    map.colorSpace = THREE.SRGBColorSpace;
    for (const texture of [map, normalMap, roughnessMap]) {
      texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
      texture.repeat.set(wood ? 5 : floor ? 3 : 3.5, wood ? 1.2 : floor ? 6 : 1.75);
      texture.anisotropy = 8;
      texture.needsUpdate = true;
    }
  }, [map, normalMap, roughnessMap, wood, floor]);
  const strength = wood ? 0.28 : floor ? 0.12 : 0.32;
  return <meshStandardMaterial map={map} normalMap={normalMap} normalScale={[strength, strength]} roughnessMap={roughnessMap}
    onBeforeCompile={shader => {
      if (floor) shader.fragmentShader = shader.fragmentShader.replace("#include <map_fragment>",
        "#include <map_fragment>\n diffuseColor.rgb = mix(vec3(0.49,0.47,0.44), diffuseColor.rgb, 0.23);");
    }}
    customProgramCacheKey={() => name}
    color={wood ? "#ffcd98" : "#fff9ee"} roughness={wood ? 0.88 : floor ? 0.66 : 1} />;
}

function FinishMaterial({ name, base }: { name: Finish; base: string }) {
  const fallback = <meshStandardMaterial color={base} roughness={0.68} />;
  return <ModelBoundary fallback={fallback}><Suspense fallback={fallback}><ScannedFinish name={name} /></Suspense></ModelBoundary>;
}

function WoodWallDetails() {
  return (
    <group>
      {[-6.36, 6.32].map(x => <mesh key={x} position={[x, 0.09, -1.5]}><boxGeometry args={[0.08, 0.18, 14]} /><meshStandardMaterial color="#282623" metalness={0.55} /></mesh>)}
      <mesh position={[0, 0.09, -8.28]}><boxGeometry args={[12.8, 0.18, 0.12]} /><meshStandardMaterial color="#282623" /></mesh>
      <mesh position={[0, 6.18, -8.18]}><boxGeometry args={[11.8, 0.055, 0.08]} /><meshStandardMaterial color="#fff1cf" emissive="#ffcc77" emissiveIntensity={3.2} /></mesh>
      <pointLight position={[0, 5.92, -7.72]} color="#ffd69a" intensity={2.2} distance={6.2} />
    </group>
  );
}

function BrandSign() {
  return (
    <group position={[0, 5.25, -8.12]}>
      <RoundedBox args={[3.6, 0.92, 0.12]} radius={0.06} smoothness={4} castShadow><meshPhysicalMaterial color="#141412" metalness={0.32} roughness={0.28} clearcoat={0.65} /></RoundedBox>
      <mesh position={[0, 0, 0.074]}><boxGeometry args={[3.28, 0.64, 0.018]} /><meshStandardMaterial color="#232420" emissive="#b9d848" emissiveIntensity={0.22} /></mesh>
      <Html center transform distanceFactor={4.25} position={[0, 0.02, 0.105]} style={{ pointerEvents: "none" }}>
        <div className="wall-wordmark"><b>DIME.</b><span>MONTRÉAL · HIGHER SIDE</span></div>
      </Html>
      <mesh position={[0, -0.55, 0.05]}><boxGeometry args={[3.95, 0.035, 0.035]} /><meshStandardMaterial color="#d7ff3f" emissive="#d7ff3f" emissiveIntensity={3.6} /></mesh>
    </group>
  );
}

const FOLDED_STACKS = [
  { x: -0.75, z: -0.52, colors: ["#d8c4a6", "#272725", "#f1eee7"] },
  { x: 0.72, z: 0.15, colors: ["#9cc2af", "#e45b63", "#292a28"] },
  { x: -0.18, z: 0.88, colors: ["#758aa1", "#eee9de", "#b88a98"] },
] as const;

function FoldedShirtsFallback({ colors }: { colors: readonly string[] }) {
  return (
    <group>
      {colors.map((color, index) => <RoundedBox key={color} args={[0.5 - index * 0.025, 0.065, 0.36]} radius={0.026} smoothness={3} position={[0, (index - 1) * 0.07, 0]} castShadow><meshStandardMaterial color={color} roughness={0.82} /></RoundedBox>)}
    </group>
  );
}

function DetailedFoldedShirts({ colors }: { colors: readonly string[] }) {
  const { scene } = useGLTF("/models/folded-tshirts.glb");
  const model = useMemo(() => {
    const copy = scene.clone(true);
    const materials = colors.map((color) => new THREE.MeshStandardMaterial({ color, roughness: 0.82, metalness: 0.01 }));
    let meshIndex = 0;
    copy.traverse((object) => {
      if (!(object instanceof THREE.Mesh)) return;
      object.material = materials[meshIndex % materials.length];
      object.castShadow = meshIndex % 2 === 0;
      object.receiveShadow = true;
      meshIndex += 1;
    });
    return copy;
  }, [colors, scene]);
  return <primitive object={model} />;
}

function FoldedStack({ colors, rotation }: { colors: readonly string[]; rotation: number }) {
  return (
    <group rotation={[0, rotation, 0]}>
      <ModelBoundary fallback={<FoldedShirtsFallback colors={colors} />}>
        <Suspense fallback={<FoldedShirtsFallback colors={colors} />}>
          <group rotation={[0, Math.PI / 2, 0]} scale={0.58}><Center><DetailedFoldedShirts colors={colors} /></Center></group>
        </Suspense>
      </ModelBoundary>
      <mesh position={[0.06, 0.155, 0.02]} rotation={[0, -0.08, 0]}><boxGeometry args={[0.18, 0.012, 0.1]} /><meshStandardMaterial color="#d7ff3f" roughness={0.56} /></mesh>
    </group>
  );
}

function MerchTable() {
  return (
    <group position={[0, 0, -4.25]}>
      <ModelBoundary fallback={<RoundedBox args={[2.9, 0.15, 5.25]} radius={0.045} smoothness={3} position={[0, 1.1, 0]} castShadow><meshPhysicalMaterial color="#20211f" roughness={0.36} metalness={0.18} clearcoat={0.35} /></RoundedBox>}>
        <Suspense fallback={<RoundedBox args={[2.9, 0.15, 5.25]} radius={0.045} smoothness={3} position={[0, 1.1, 0]} castShadow><meshPhysicalMaterial color="#20211f" roughness={0.36} metalness={0.18} clearcoat={0.35} /></RoundedBox>}>
          <BlenderFixture name="MerchTable" />
        </Suspense>
      </ModelBoundary>
      {FOLDED_STACKS.map((stack, stackIndex) => <group key={stackIndex} position={[stack.x, 1.37, stack.z]}><FoldedStack colors={stack.colors} rotation={(stackIndex - 1) * 0.11} /></group>)}
      <group position={[0.84, 1.46, -1.52]} rotation={[0, -0.16, 0]}>
        <mesh><boxGeometry args={[0.72, 0.48, 0.035]} /><meshStandardMaterial color="#ece8de" /></mesh>
        <Html center transform distanceFactor={7} position={[0, 0, 0.025]} style={{ pointerEvents: "none" }}><div className="table-card">NEW DROP<br /><b>002</b></div></Html>
      </group>
      <pointLight position={[0, 0.9, 0]} color="#d7ff3f" intensity={0.38} distance={3.4} />
    </group>
  );
}

function FloorTiles({ onTravel }: { onTravel: (point: THREE.Vector3) => void }) {
  const marker = useRef<THREE.Mesh>(null);
  const [destination, setDestination] = useState(new THREE.Vector3(0, 0.035, 1.8));
  useFrame((state) => {
    if (!marker.current) return;
    const pulse = 1 + Math.sin(state.clock.elapsedTime * 4.5) * 0.12;
    marker.current.scale.setScalar(pulse);
  });
  const handleClick = (event: ThreeEvent<MouseEvent>) => {
    if (event.delta >= 5) return;
    if (event.intersections[0]?.object !== event.object) return;
    const next = new THREE.Vector3(
      clamp(event.point.x, STORE_MOVEMENT_BOUNDS.min.x, STORE_MOVEMENT_BOUNDS.max.x),
      0.035,
      clamp(event.point.z, STORE_MOVEMENT_BOUNDS.min.z, STORE_MOVEMENT_BOUNDS.max.z),
    );
    setDestination(next);
    onTravel(next);
  };
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow onClick={handleClick}>
        <planeGeometry args={[13, 26]} /><FinishMaterial name="concrete_floor_02" base="#cac6be" />
      </mesh>
      <mesh ref={marker} position={destination} rotation={[-Math.PI / 2, 0, 0]}><ringGeometry args={[0.18, 0.25, 36]} /><meshBasicMaterial color="#d7ff3f" transparent opacity={0.9} depthWrite={false} /></mesh>
    </group>
  );
}

function Store({ view, navRequest, controlsRef, onSelect, onTravel, onInteract }: {
  view: ViewName;
  navRequest: number;
  controlsRef: React.RefObject<CameraControlsImpl | null>;
  onSelect: (product: Product) => void;
  onTravel: () => void;
  onInteract: () => void;
}) {
  const ruby = PRODUCTS.find((product) => product.id === "glasses")!;
  const aqua = PRODUCTS.find((product) => product.id === "aquamarine")!;
  const aviator = PRODUCTS.find((product) => product.id === "blue-light-aviator")!;
  const hat = PRODUCTS.find((product) => product.id === "hat")!;
  const bag = PRODUCTS.find((product) => product.id === "bag")!;
  const battery = PRODUCTS.find((product) => product.id === "battery")!;
  const featured = PRODUCTS.filter((product) => product.featured);
  const lookAnchor = useRef<{ position: THREE.Vector3; distance: number; fallbackDirection: THREE.Vector3 } | null>(null);
  const activeControlAction = useRef<number>(CameraControlsImpl.ACTION.NONE);

  useEffect(() => {
    const controls = controlsRef.current;
    if (!controls) return;
    const destination = VIEWS[view];
    controls.setLookAt(...destination.position, ...destination.target, true);
  }, [view, navRequest, controlsRef]);

  useEffect(() => {
    controlsRef.current?.setBoundary(STORE_TARGET_BOUNDS);
  }, [controlsRef]);

  const travelTo = (point: THREE.Vector3) => {
    const controls = controlsRef.current;
    if (!controls) return;
    const currentPosition = controls.getPosition(new THREE.Vector3(), false);
    const currentTarget = controls.getTarget(new THREE.Vector3(), false);
    const viewDirection = currentTarget.sub(currentPosition);
    if (viewDirection.lengthSq() < 0.0001) viewDirection.set(0, 0, -1);
    const lookDistance = clamp(viewDirection.length(), 2.6, FIRST_PERSON_LOOK_DISTANCE);
    viewDirection.normalize();
    const nextPosition = new THREE.Vector3(
      point.x,
      clamp(currentPosition.y, FLOOR_TRAVEL_MIN_EYE_HEIGHT, STORE_MOVEMENT_BOUNDS.max.y),
      point.z,
    );
    STORE_MOVEMENT_BOUNDS.clampPoint(nextPosition, nextPosition);
    const nextTarget = nextPosition.clone().addScaledVector(viewDirection, lookDistance);
    controls.setLookAt(nextPosition.x, nextPosition.y, nextPosition.z, nextTarget.x, nextTarget.y, nextTarget.z, true);
    onTravel();
  };

  const captureFirstPersonLookAnchor = (controls: CameraControlsImpl) => {
    const position = controls.getPosition(new THREE.Vector3(), false);
    const target = controls.getTarget(new THREE.Vector3(), false);
    const fallbackDirection = target.sub(position);
    if (fallbackDirection.lengthSq() < 0.0001) fallbackDirection.set(0, 0, -1);
    fallbackDirection.normalize();
    return { position: position.clone(), distance: FIRST_PERSON_LOOK_DISTANCE, fallbackDirection };
  };

  const reanchorFirstPersonLook = (controls: CameraControlsImpl) => {
    const anchor = lookAnchor.current;
    if (!anchor) return;
    const intendedPosition = controls.getPosition(new THREE.Vector3(), true);
    const intendedTarget = controls.getTarget(new THREE.Vector3(), true);
    const viewDirection = intendedTarget.sub(intendedPosition);
    if (viewDirection.lengthSq() < 0.0001) viewDirection.copy(anchor.fallbackDirection);
    viewDirection.normalize();
    const target = anchor.position.clone().addScaledVector(viewDirection, anchor.distance);
    controls.setLookAt(anchor.position.x, anchor.position.y, anchor.position.z, target.x, target.y, target.z, false);
  };

  const clampControlledCamera = (controls: CameraControlsImpl) => {
    const intendedPosition = controls.getPosition(new THREE.Vector3(), true);
    const boundedPosition = STORE_MOVEMENT_BOUNDS.clampPoint(intendedPosition, new THREE.Vector3());
    if (boundedPosition.distanceToSquared(intendedPosition) < 0.000001) return;
    const intendedTarget = controls.getTarget(new THREE.Vector3(), true);
    const viewDirection = intendedTarget.sub(intendedPosition);
    const lookDistance = Math.max(0.01, viewDirection.length());
    if (viewDirection.lengthSq() < 0.0001) viewDirection.set(0, 0, -1);
    viewDirection.normalize();
    const boundedTarget = boundedPosition.clone().addScaledVector(viewDirection, lookDistance);
    controls.setLookAt(boundedPosition.x, boundedPosition.y, boundedPosition.z, boundedTarget.x, boundedTarget.y, boundedTarget.z, false);
  };

  const handleControlStart = () => {
    onInteract();
    const controls = controlsRef.current;
    if (!controls) return;
    const action = controls.currentAction;
    activeControlAction.current = action;
    if (!isFirstPersonLookAction(action)) {
      lookAnchor.current = null;
      return;
    }
    const anchor = captureFirstPersonLookAnchor(controls);
    lookAnchor.current = anchor;
    const anchoredTarget = anchor.position.clone().addScaledVector(anchor.fallbackDirection, anchor.distance);
    controls.setLookAt(anchor.position.x, anchor.position.y, anchor.position.z, anchoredTarget.x, anchoredTarget.y, anchoredTarget.z, false);
  };

  const handleControl = () => {
    const controls = controlsRef.current;
    if (!controls) return;
    const action = controls.currentAction;
    if (action !== CameraControlsImpl.ACTION.NONE) activeControlAction.current = action;
    if (isFirstPersonLookAction(action)) {
      if (!lookAnchor.current) lookAnchor.current = captureFirstPersonLookAnchor(controls);
      reanchorFirstPersonLook(controls);
    } else {
      clampControlledCamera(controls);
    }
  };

  const handleControlEnd = () => {
    const controls = controlsRef.current;
    if (!controls) return;
    if (isFirstPersonLookAction(activeControlAction.current)) reanchorFirstPersonLook(controls);
    else clampControlledCamera(controls);
    lookAnchor.current = null;
    activeControlAction.current = CameraControlsImpl.ACTION.NONE;
  };

  return (
    <>
      <color attach="background" args={["#d9d6ce"]} /><fog attach="fog" args={["#d9d6ce", 17, 32]} />
      <hemisphereLight args={["#f4f7ff", "#ac7852", 0.65]} />
      <directionalLight
        position={[10, 7, 3]}
        color="#fff2dd" intensity={2.85} shadow-radius={3}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-near={1}
        shadow-camera-far={30}
        shadow-camera-left={-9}
        shadow-camera-right={9}
        shadow-camera-top={9}
        shadow-camera-bottom={-9}
        shadow-normalBias={0.025}
        shadow-bias={-0.00025}
      />
      <FloorTiles onTravel={travelTo} />
      <mesh position={[0, 3.5, -8.5]} receiveShadow><boxGeometry args={[13, 7, 0.3]} /><FinishMaterial name="wood_table_001" base="#613e28" /></mesh>
      {[-4.35, -2.17, 0, 2.17, 4.35].map((x, index) => <mesh key={x} position={[x, 3.5, -8.31]}><boxGeometry args={[0.045, 7, 0.05]} /><meshStandardMaterial color={index % 2 ? "#341d16" : "#5a3425"} /></mesh>)}
      <WoodWallDetails /><BrandSign />
      <mesh receiveShadow position={[-6.5, 3.5, -1.5]}><boxGeometry args={[0.28, 7, 14]} /><FinishMaterial name="plastered_wall_02" base="#aaa59c" /></mesh>
      <mesh position={[6.5, 3.5, -1.5]}><boxGeometry args={[0.2, 7, 14]} /><meshPhysicalMaterial color="#b8c1bd" transparent opacity={0.22} roughness={0.08} transmission={0.58} /></mesh>
      {[-8.3,-6,-3,0,3,5.4].map(z => <mesh castShadow key={z} position={[6.35,3.5,z]}><boxGeometry args={[0.17,7,0.095]} /><meshStandardMaterial color="#202421" metalness={0.72} /></mesh>)}
      {[0.64, 4.8, 6.9].map(y => <mesh castShadow key={y} position={[6.35,y,-1.5]}><boxGeometry args={[0.16,0.11,14]} /><meshStandardMaterial color="#242825" metalness={0.6} /></mesh>)}
      <mesh position={[6.36,0.3,-1.5]}><boxGeometry args={[0.26,0.6,14]} /><meshStandardMaterial color="#aaa69c" /></mesh>
      <mesh position={[6.23,0.65,-1.5]}><boxGeometry args={[0.54,0.075,14]} /><meshStandardMaterial color="#61432d" /></mesh>
      <mesh position={[0, 7, -1.5]} rotation={[Math.PI / 2, 0, 0]}><planeGeometry args={[13, 14]} /><meshStandardMaterial color="#242627" roughness={0.88} /></mesh>
      {[-4.2, -1.4, 1.4, 4.2].map((x) => <mesh key={x} position={[x, 6.65, -2]} rotation={[Math.PI / 2, 0, 0]}><cylinderGeometry args={[0.065, 0.065, 13, 20]} /><meshStandardMaterial color="#747775" metalness={0.82} roughness={0.28} /></mesh>)}
      {[-5.9, -2.1, 1.7].map((z, index) => <CeilingFan key={z} position={[index % 2 ? 2 : -1.5, 6.45, z]} speed={0.75 + index * 0.15} />)}
      {[-4.2,-1.4,1.4,4.2].map(x => <group key={x} position={[x,6.43,-2]}>
        {[-5.5,-1.8,1.8,5.4].map(z => <group key={z} position={[0,0,z]}>
          <mesh><cylinderGeometry args={[0.115,0.135,0.38,24]} /><meshStandardMaterial color="#18191a" metalness={0.6} /></mesh>
          <mesh position={[0,-0.191,0]}><cylinderGeometry args={[0.109,0.109,0.008,24]} /><meshStandardMaterial emissive="#ffdcab" emissiveIntensity={3} /></mesh>
        </group>)}
      </group>)}
      {[-4.2,0,4.2].map(x => <group key={x} position={[x,6.2,x===0 ? -5 : -2.8]}>
        <spotLight intensity={x===0 ? 76 : 48} angle={0.68} penumbra={0.86} distance={11} color={x>0 ? "#f2faff" : "#ffdfb3"}
          ref={light => { if (light && light.parent) { light.parent.add(light.target); light.target.position.set(x===0 ? 0 : Math.sign(x)*0.6,-4,x===0 ? -3 : -1); } }} />
      </group>)}
      <group position={[0, 2.55, -8.1]}>{featured.map((product, index) => <ModelBoundary key={product.id} fallback={null}><Suspense fallback={null}><ProductFrame product={product} position={[(index - 1.5) * 2.45, 0, 0]} onSelect={onSelect} /></Suspense></ModelBoundary>)}</group>
      <ConcreteCounter /><ApparelRack z={-2.8} products={featured} onSelect={onSelect} /><ApparelRack z={-6.35} products={featured} onSelect={onSelect} />
      <SunglassesDisplay product={ruby} position={[3.15, 0, -2.35]} lensColor="#e24553" onSelect={onSelect} />
      <SunglassesDisplay product={aqua} position={[4.95, 0, -2.9]} lensColor="#42c6de" onSelect={onSelect} />
      <AviatorDisplay product={aviator} position={[3.75, 0, -4.7]} onSelect={onSelect} />
      <BatteryLab product={battery} onSelect={onSelect} />
      <SnapbackDisplay product={hat} position={[6.04, 1.84, -4.15]} onSelect={onSelect} />
      <DuffleDisplay product={bag} position={[6.02, 3.75, -5.85]} onSelect={onSelect} />
      <ArtDeckWall />
      <MerchTable />
      {[[-0.78, -2.4], [0.78, -3.8], [-0.78, -5.2]].map(([x, z], index) => <group key={index} position={[x, 0, z]}><mesh position={[0, 0.42, 0]}><cylinderGeometry args={[0.24, 0.28, 0.84, 20]} /><meshStandardMaterial color="#31322f" metalness={0.55} /></mesh><mesh position={[0, 0.87, 0]}><cylinderGeometry args={[0.43, 0.43, 0.08, 24]} /><meshStandardMaterial color="#5c4939" /></mesh></group>)}
      <ContactShadows frames={1} position={[0, 0.014, -2]} opacity={0.58} scale={18} blur={2.1} far={3} resolution={512} />
      <ModelBoundary fallback={null}><Suspense fallback={null}><Environment environmentIntensity={0.52} files="/environment/empty-warehouse-1k.hdr" /></Suspense></ModelBoundary>
      <CameraControls
        ref={controlsRef}
        makeDefault
        minDistance={2.2}
        maxDistance={13}
        minZoom={0.75}
        maxZoom={1.5}
        minPolarAngle={0.32}
        maxPolarAngle={2.18}
        smoothTime={0.46}
        draggingSmoothTime={0.1}
        dollyToCursor={false}
        truckSpeed={1.25}
        dollySpeed={0.9}
        boundaryFriction={0.18}
        mouseButtons={{ left: CameraControlsImpl.ACTION.ROTATE, middle: CameraControlsImpl.ACTION.ZOOM, right: CameraControlsImpl.ACTION.TRUCK, wheel: CameraControlsImpl.ACTION.NONE }}
        touches={{ one: CameraControlsImpl.ACTION.TOUCH_ROTATE, two: CameraControlsImpl.ACTION.TOUCH_ZOOM_TRUCK, three: CameraControlsImpl.ACTION.TOUCH_TRUCK }}
        onControlStart={handleControlStart}
        onControl={handleControl}
        onControlEnd={handleControlEnd}
      />
    </>
  );
}

function ProductPanel({ product, onClose, onAdd, onNext, onPrevious }: { product: Product; onClose: () => void; onAdd: (product: Product, quantity: number) => void; onNext: () => void; onPrevious: () => void }) {
  const [quantity, setQuantity] = useState(1);
  const [size, setSize] = useState("M");
  useEffect(() => { setQuantity(1); setSize("M"); }, [product]);
  return (
    <aside className="product-panel" aria-live="polite">
      <button className="panel-close" onClick={onClose} aria-label="Close product details"><X size={18} /></button>
      <div className="panel-arrows"><button onClick={onPrevious} aria-label="Previous product"><ArrowLeft size={16} /></button><button onClick={onNext} aria-label="Next product"><ArrowRight size={16} /></button></div>
      <div className="product-image"><img src={product.image} alt={product.name} /></div>
      <div className="product-copy">
        <p className="product-kicker">{product.category}</p><h2>{product.name}</h2><p className="price">${product.price.toFixed(2)}</p><p className="description">{product.description}</p>
        <div className="option-row"><span>COLOR</span><button className="swatch" style={{ background: product.color }} aria-label="Selected color" /></div>
        {(product.department === "apparel" || product.id === "resin") && <div className="size-row"><span>SIZE</span>{["S", "M", "L", "XL"].map((option) => <button key={option} onClick={() => setSize(option)} className={size === option ? "active" : ""}>{option}</button>)}</div>}
        <div className="buy-row"><div className="quantity"><button onClick={() => setQuantity(Math.max(1, quantity - 1))} aria-label="Decrease quantity"><Minus size={13} /></button><span>{quantity}</span><button onClick={() => setQuantity(quantity + 1)} aria-label="Increase quantity"><Plus size={13} /></button></div><button className="add-button" onClick={() => onAdd(product, quantity)}>ADD TO BAG <ArrowRight size={16} /></button></div>
      </div>
    </aside>
  );
}

function MovementControls({ onMove, onTurn }: {
  onMove: (direction: CameraMoveDirection) => void;
  onTurn: (amount: number) => void;
}) {
  const holdDelay = useRef<number | null>(null);
  const holdRepeat = useRef<number | null>(null);
  const pointerTriggered = useRef(false);

  const clearTimers = useCallback(() => {
    if (holdDelay.current !== null) window.clearTimeout(holdDelay.current);
    if (holdRepeat.current !== null) window.clearInterval(holdRepeat.current);
    holdDelay.current = null;
    holdRepeat.current = null;
  }, []);

  const stopHold = useCallback(() => {
    clearTimers();
    window.setTimeout(() => { pointerTriggered.current = false; }, 0);
  }, [clearTimers]);

  useEffect(() => {
    window.addEventListener("pointerup", stopHold);
    window.addEventListener("blur", stopHold);
    return () => {
      window.removeEventListener("pointerup", stopHold);
      window.removeEventListener("blur", stopHold);
      clearTimers();
    };
  }, [clearTimers, stopHold]);

  const startHold = (event: ReactPointerEvent<HTMLButtonElement>, direction: CameraMoveDirection) => {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    clearTimers();
    pointerTriggered.current = true;
    event.currentTarget.setPointerCapture(event.pointerId);
    onMove(direction);
    holdDelay.current = window.setTimeout(() => {
      holdRepeat.current = window.setInterval(() => onMove(direction), 105);
    }, 310);
  };

  const keyboardClick = (direction: CameraMoveDirection) => {
    if (pointerTriggered.current) return;
    onMove(direction);
  };

  const moveButton = (direction: CameraMoveDirection, label: string, shortcut: string, icon: ReactNode, className: string) => (
    <button
      className={className}
      aria-label={label}
      aria-keyshortcuts={shortcut}
      onPointerDown={(event) => startHold(event, direction)}
      onPointerCancel={stopHold}
      onClick={() => keyboardClick(direction)}
    >
      {icon}<kbd>{shortcut}</kbd>
    </button>
  );

  return (
    <div className="look-pad" aria-label="Move and look around controls">
      <div className="control-cluster move-cluster">
        <span className="control-label">MOVE <small>X / Z</small></span>
        <div className="move-grid">
          {moveButton("forward", "Move forward", "W", <ArrowUp size={14} />, "move-forward")}
          {moveButton("left", "Move left", "A", <ArrowLeft size={14} />, "move-left")}
          <span className="move-origin" aria-hidden="true"><Move3D size={13} /></span>
          {moveButton("right", "Move right", "D", <ArrowRight size={14} />, "move-right")}
          {moveButton("back", "Move backward", "S", <ArrowDown size={14} />, "move-back")}
        </div>
      </div>
      <div className="control-cluster height-cluster">
        <span className="control-label">HEIGHT <small>Y</small></span>
        {moveButton("up", "Elevate camera", "E", <ArrowUp size={15} />, "height-up")}
        {moveButton("down", "Lower camera", "Q", <ArrowDown size={15} />, "height-down")}
      </div>
      <div className="control-cluster look-cluster">
        <span className="control-label">TURN <small>ARROWS</small></span>
        <div className="turn-buttons">
          <button onClick={() => onTurn(Math.PI / 4)} aria-label="Turn left" aria-keyshortcuts="ArrowLeft"><ArrowLeft size={17} /></button>
          <button onClick={() => onTurn(-Math.PI / 4)} aria-label="Turn right" aria-keyshortcuts="ArrowRight"><ArrowRight size={17} /></button>
        </div>
        <small className="drag-copy">DRAG TO LOOK</small>
      </div>
    </div>
  );
}

function StoreMap({ view, navigate }: { view: ViewName; navigate: (view: ViewName) => void }) {
  return (
    <aside className="mini-map" aria-label="Dime store map">
      <div className="map-title"><span>STORE MAP</span><Compass size={13} /></div>
      <div className="map-floor">
        <button className={`map-zone map-new ${view === "new" ? "active" : ""}`} onClick={() => navigate("new")}><i />NEW</button>
        <button className={`map-zone map-apparel ${view === "apparel" ? "active" : ""}`} onClick={() => navigate("apparel")}><i />APPAREL</button>
        <button className={`map-zone map-accessories ${view === "accessories" ? "active" : ""}`} onClick={() => navigate("accessories")}><i />EYEWEAR</button>
        <button className={`map-zone map-battery ${view === "batteries" ? "active" : ""}`} onClick={() => navigate("batteries")}><i />BATTERY</button>
        <span className="map-aisle" /><span className="you-are-here">YOU</span>
      </div>
      <button className="map-reset" onClick={() => navigate("overview")}><LocateFixed size={12} /> RESET VIEW</button>
    </aside>
  );
}

export default function Home() {
  const controlsRef = useRef<CameraControlsImpl>(null);
  const sceneWrapRef = useRef<HTMLElement | null>(null);
  const [started, setStarted] = useState(false);
  const [view, setView] = useState<ViewName>("overview");
  const [navRequest, setNavRequest] = useState(0);
  const [selected, setSelected] = useState<Product | null>(null);
  const [bagCount, setBagCount] = useState(0);
  const [added, setAdded] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(true);
  const [locationLabel, setLocationLabel] = useState(VIEWS.overview.label);

  const navigate = (next: ViewName) => {
    setStarted(true); setSelected(null); setView(next); setNavRequest((request) => request + 1); setMenuOpen(false); setLocationLabel(VIEWS[next].label);
  };
  const addToBag = (_product: Product, quantity: number) => {
    setBagCount((count) => count + quantity); setAdded(true); window.setTimeout(() => setAdded(false), 1800);
  };
  const cycleProduct = (direction: number) => {
    if (!selected) return;
    const index = PRODUCTS.findIndex((product) => product.id === selected.id);
    setSelected(PRODUCTS[(index + direction + PRODUCTS.length) % PRODUCTS.length]);
  };
  const zoom = (amount: number) => {
    const controls = controlsRef.current;
    if (!controls) return;
    controls.zoomTo(clamp(controls.camera.zoom + amount, 0.75, 1.5), true);
  };
  const turn = useCallback((amount: number) => {
    const controls = controlsRef.current;
    if (!controls) return;
    const position = controls.getPosition(new THREE.Vector3(), false);
    const target = controls.getTarget(new THREE.Vector3(), false);
    const viewDirection = target.sub(position);
    if (viewDirection.lengthSq() < 0.0001) viewDirection.set(0, 0, -1);
    viewDirection.normalize().applyAxisAngle(new THREE.Vector3(0, 1, 0), amount);
    const nextTarget = position.clone().addScaledVector(viewDirection, FIRST_PERSON_LOOK_DISTANCE);
    controls.setLookAt(position.x, position.y, position.z, nextTarget.x, nextTarget.y, nextTarget.z, false);
    setLocationLabel("FREE EXPLORE");
  }, []);
  const moveCameraAlongView = useCallback((distance: number) => {
    const controls = controlsRef.current;
    if (!controls) return;

    const position = controls.getPosition(new THREE.Vector3(), true);
    const target = controls.getTarget(new THREE.Vector3(), true);
    const viewDirection = target.clone().sub(position);
    if (viewDirection.lengthSq() < 0.0001) viewDirection.set(0, 0, -1);
    const forward = viewDirection.clone().setY(0);
    if (forward.lengthSq() < 0.0001) forward.set(0, 0, -1);
    forward.normalize();

    const safeDelta = clampCameraTranslation(forward.multiplyScalar(distance), position);
    if (safeDelta.lengthSq() < 0.000001) return;
    const nextPosition = position.clone().add(safeDelta);
    const nextTarget = target.clone().add(safeDelta);
    controls.setLookAt(nextPosition.x, nextPosition.y, nextPosition.z, nextTarget.x, nextTarget.y, nextTarget.z, true);
    setLocationLabel("FREE EXPLORE");
  }, []);
  const moveCamera = useCallback((direction: CameraMoveDirection) => {
    const controls = controlsRef.current;
    if (!controls) return;

    if (direction === "forward" || direction === "back") {
      moveCameraAlongView(direction === "forward" ? 0.42 : -0.42);
      return;
    }

    const position = controls.getPosition(new THREE.Vector3(), true);
    const target = controls.getTarget(new THREE.Vector3(), true);
    const viewDirection = target.clone().sub(position);
    if (viewDirection.lengthSq() < 0.0001) viewDirection.set(0, 0, -1);
    const lookDistance = clamp(viewDirection.length(), 2.6, 4.2);
    viewDirection.normalize();
    const forward = viewDirection.clone().setY(0);
    if (forward.lengthSq() < 0.0001) forward.set(0, 0, -1);
    forward.normalize();
    const right = forward.clone().cross(new THREE.Vector3(0, 1, 0)).normalize();
    const delta = new THREE.Vector3();
    const travelStep = 0.42;
    const heightStep = 0.34;

    if (direction === "left") delta.copy(right).multiplyScalar(-travelStep);
    if (direction === "right") delta.copy(right).multiplyScalar(travelStep);
    if (direction === "up") delta.set(0, heightStep, 0);
    if (direction === "down") delta.set(0, -heightStep, 0);

    const safeDelta = clampCameraTranslation(delta, position);
    if (safeDelta.lengthSq() < 0.000001) return;
    const nextPosition = position.clone().add(safeDelta);
    const nextTarget = nextPosition.clone().addScaledVector(viewDirection, lookDistance);
    controls.setLookAt(nextPosition.x, nextPosition.y, nextPosition.z, nextTarget.x, nextTarget.y, nextTarget.z, true);
    setLocationLabel("FREE EXPLORE");
  }, [moveCameraAlongView]);
  useEffect(() => {
    const scene = sceneWrapRef.current;
    if (!scene) return;

    const handleWheel = (event: WheelEvent) => {
      if (!started || selected) return;
      event.preventDefault();
      setHelpOpen(false);

      const controls = controlsRef.current;
      if (!controls) return;
      if (event.ctrlKey) {
        const pinchZoom = clamp(-event.deltaY * 0.006, -0.18, 0.18);
        controls.zoomTo(clamp(controls.camera.zoom + pinchZoom, 0.75, 1.5), true);
        return;
      }

      const pixels = event.deltaMode === WheelEvent.DOM_DELTA_LINE
        ? event.deltaY * 16
        : event.deltaMode === WheelEvent.DOM_DELTA_PAGE
          ? event.deltaY * scene.clientHeight
          : event.deltaY;
      const distance = clamp(-pixels * 0.005, -0.75, 0.75);
      if (Math.abs(distance) > 0.001) moveCameraAlongView(distance);
    };

    scene.addEventListener("wheel", handleWheel, { passive: false });
    return () => scene.removeEventListener("wheel", handleWheel);
  }, [moveCameraAlongView, selected, started]);
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (!started || selected || event.metaKey || event.ctrlKey || event.altKey) return;
      if (isEditableKeyboardTarget(event.target)) return;
      if (event.key === "ArrowLeft") { event.preventDefault(); turn(Math.PI / 7); return; }
      if (event.key === "ArrowRight") { event.preventDefault(); turn(-Math.PI / 7); return; }
      const key = event.key.toLowerCase();
      const movement: Partial<Record<string, CameraMoveDirection>> = {
        w: "forward",
        s: "back",
        a: "left",
        d: "right",
        q: "down",
        e: "up",
      };
      const direction = movement[key];
      if (direction) { event.preventDefault(); moveCamera(direction); }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [moveCamera, selected, started, turn]);
  const railProducts = useMemo(() => view === "overview" || view === "new" ? PRODUCTS : PRODUCTS.filter((product) => product.department === view), [view]);

  return (
    <main className="experience-shell">
      <header className="topbar">
        <button className="menu-button" onClick={() => setMenuOpen(!menuOpen)} aria-label="Open store navigation"><Menu size={19} /></button>
        <a className="wordmark" href="#" onClick={(event) => { event.preventDefault(); setStarted(false); navigate("overview"); }}>DIME.</a>
        <span className="edition">VIRTUAL FLAGSHIP / 002</span>
        <button className="bag" aria-label={`${bagCount} items in shopping bag`}><ShoppingBag size={18} /><span>{bagCount}</span></button>
      </header>

      <nav className={`store-nav ${menuOpen ? "open" : ""}`} aria-label="Store departments">
        <button onClick={() => navigate("new")} className={view === "new" ? "active" : ""}>01 <span>NEW DROP</span></button>
        <button onClick={() => navigate("apparel")} className={view === "apparel" ? "active" : ""}>02 <span>APPAREL</span></button>
        <button onClick={() => navigate("accessories")} className={view === "accessories" ? "active" : ""}>03 <span>EYEWEAR</span></button>
        <button onClick={() => navigate("batteries")} className={view === "batteries" ? "active" : ""}>04 <span>BATTERIES</span></button>
      </nav>

      <section ref={sceneWrapRef} className="scene-wrap" aria-label="Interactive 3D Dime store">
        <Canvas fallback={<p>Enable WebGL to explore the 3D store.</p>} shadows camera={{ position: [3.05, 2.85, 5.15], fov: 50 }} dpr={[1, 1.75]} gl={{ antialias: true, powerPreference: "high-performance" }} onCreated={({ gl }) => { gl.toneMapping = THREE.ACESFilmicToneMapping; gl.toneMappingExposure = 1.08; }}>
          <Suspense fallback={<Html center>Loading store…</Html>}><Store view={view} navRequest={navRequest} controlsRef={controlsRef} onSelect={setSelected} onTravel={() => { setStarted(true); setLocationLabel("FREE EXPLORE"); }} onInteract={() => setHelpOpen(false)} /></Suspense>
        </Canvas>
      </section>

      {!started && <div className="intro-card"><button className="enter" onClick={() => navigate("new")}>ENTER STORE <ArrowRight size={17} /></button></div>}

      {started && !selected && <>
        <div className="view-ui"><div><p>NOW VIEWING</p><strong>{locationLabel}</strong></div><div className="view-controls" aria-label="Optical zoom controls"><button type="button" onClick={() => zoom(0.15)} aria-label="Zoom in" title="Zoom in"><ZoomIn size={16} /></button><button type="button" onClick={() => zoom(-0.15)} aria-label="Zoom out" title="Zoom out"><ZoomOut size={16} /></button></div></div>
        <MovementControls onMove={moveCamera} onTurn={turn} />
        <div className="product-rail" aria-label="Products in this area">{railProducts.map((product) => <button key={product.id} onClick={() => setSelected(product)} className={product.category === "EYEWEAR" ? "eyewear-product" : ""}><img src={product.image} alt="" /><span>{product.name}</span></button>)}</div>
        <StoreMap view={view} navigate={navigate} />
      </>}

      {started && helpOpen && !selected && <div className="controls-coach"><button onClick={() => setHelpOpen(false)} aria-label="Dismiss navigation help"><X size={13} /></button><p>FULL STORE CONTROLS</p><div><span><Rotate3D size={15} /><b>DRAG</b><small>turn around</small></span><span><LocateFixed size={15} /><b>CLICK FLOOR</b><small>move there</small></span><span><Move3D size={15} /><b>W A S D</b><small>move freely</small></span><span><ArrowUp size={15} /><b>Q / E</b><small>down / up</small></span><span><Move3D size={15} /><b>SCROLL</b><small>forward / back</small></span><span><MousePointer2 size={15} /><b>RIGHT DRAG</b><small>side-step</small></span></div><p className="asset-credit">3D aviator eyewear adapted from <a href="https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/SunglassesKhronos" target="_blank" rel="noreferrer">Sunglasses Khronos</a> by Darmstadt Graphics Group / Eric Chadwick, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>. <a href="https://poly.pizza/m/8HBhazMls_z" target="_blank" rel="noreferrer">Folded T-shirts</a> by sirkitree, <a href="https://creativecommons.org/licenses/by/3.0/" target="_blank" rel="noreferrer">CC BY 3.0</a>.</p></div>}
      <button className="info-button" onClick={() => setHelpOpen(!helpOpen)} aria-label="Navigation help"><Info size={16} /></button>
      {selected && <ProductPanel product={selected} onClose={() => setSelected(null)} onAdd={addToBag} onNext={() => cycleProduct(1)} onPrevious={() => cycleProduct(-1)} />}
      <div className={`toast ${added ? "show" : ""}`}><Check size={15} /> ADDED TO YOUR BAG</div>
    </main>
  );
}
