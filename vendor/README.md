# three.js

`three.js` in this folder is [three.js](https://threejs.org) 0.187.0, cut down to the parts the site uses.

To rebuild it, save this as `entry.js`:

```js
export {
  WebGLRenderer, Scene, PerspectiveCamera, Color, Vector2, Vector3, Vector4, Matrix3, Matrix4, Quaternion, Euler,
  InstancedMesh, Mesh, Group, Object3D, BufferGeometry, BufferAttribute, InstancedBufferAttribute, PlaneGeometry, BoxGeometry, CircleGeometry, RingGeometry, SphereGeometry, CylinderGeometry, TubeGeometry,
  Shape, ShapeGeometry, CatmullRomCurve3, Line, LineBasicMaterial, LineDashedMaterial,
  MeshStandardMaterial, MeshBasicMaterial, ShadowMaterial, DirectionalLight, HemisphereLight,
  PMREMGenerator, NeutralToneMapping, NoToneMapping, SRGBColorSpace, PCFShadowMap, PCFSoftShadowMap, VSMShadowMap, DynamicDrawUsage, DoubleSide, FrontSide, MathUtils, Raycaster, Plane,
} from 'three';
export { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
```

Then run:

```bash
npm install three@0.187.0 esbuild
```

```bash
npx esbuild entry.js --bundle --minify --format=esm --outfile=three.js
```

## Licence

```
The MIT License

Copyright © 2010-2026 three.js authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```
