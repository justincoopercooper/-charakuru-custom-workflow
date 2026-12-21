#!/usr/bin/env node
/**
 * align_head_to_neck.mjs
 *
 * Aligns `placements.head` and `placements.hair` X/Y (left/right & front/back)
 * directly over the body's neck collar vertical line in Charakuru's exact
 * Three.js / Blender coordinate frame.
 *
 * Why: When long hair is fused into `head_neutral`, official `early-place.mjs`
 * uses the hair tail (`skinBottom`) as the head base and fails to catch large
 * forward/backward offsets (e.g. 15 cm "turtle neck"). This script measures the
 * upper cranium/face band (top 38% vertically, ignoring long hair tails) and
 * shifts head/hair X/Y so it sits directly above the body neck center.
 *
 * Usage (run from D:\charakuru):
 *   node <skill>/scripts/align_head_to_neck.mjs <characterIdOrFolder> [--dry-run] [--scale N] [--z N]
 */
import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

function parseArgs(argv) {
  const args = { target: null, dryRun: false, scale: null, z: null, kit: 'D:\\charakuru', neckFrac: 0.04, headTopFrac: 0.38, backBias: 0.025 };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--dry-run') args.dryRun = true;
    else if (a === '--scale') args.scale = Number(argv[++i]);
    else if (a === '--z') args.z = Number(argv[++i]);
    else if (a === '--kit') args.kit = argv[++i];
    else if (a === '--neck-frac') args.neckFrac = Number(argv[++i]);
    else if (a === '--head-top-frac') args.headTopFrac = Number(argv[++i]);
    else if (a === '--back-bias') args.backBias = Number(argv[++i]);
    else if (!args.target) args.target = a;
    else throw new Error(`Unknown argument: ${a}`);
  }
  if (!args.target) throw new Error('Usage: node align_head_to_neck.mjs <charIdOrFolder> [--dry-run] [--scale N] [--z N] [--back-bias M]');
  return args;
}

const ext = (arr, k) => {
  let lo = Infinity, hi = -Infinity;
  for (const v of arr) { if (v[k] < lo) lo = v[k]; if (v[k] > hi) hi = v[k]; }
  return [lo, hi];
};

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const kitUrl = (rel) => pathToFileURL(path.join(args.kit, rel)).href;
  const { resolveCharacter } = await import(kitUrl('scripts/store/characters.mjs'));
  const { readProject, fileIn } = await import(kitUrl('scripts/store/project-folder.mjs'));
  const { updateCharacter } = await import(kitUrl('scripts/early-store.mjs'));
  const { loadThree } = await import(kitUrl('scripts/tripo-receive.mjs'));
  const { cleanPlacement } = await import(kitUrl('public/app/steps/early-data.mjs'));

  const folder = resolveCharacter(args.target);
  const { project: p } = await readProject(folder);
  const { parseModel, orient, disposeModel } = await loadThree();

  async function partPoints(role) {
    const a = p.assets.find((x) => x.role === role);
    if (!a) return [];
    const root = await parseModel(new Uint8Array(await fs.readFile(fileIn(folder, a.path))), { ignoreTextures: true });
    try {
      const w = orient(root, a.orientation);
      w.updateMatrixWorld(true);
      const n = a.normalization || { scale: 1, offset: [0, 0, 0] };
      const out = [];
      w.traverse((o) => {
        if (!o.isMesh) return;
        const pos = o.geometry.attributes.position;
        const e = o.matrixWorld.elements;
        for (let i = 0; i < pos.count; i++) {
          const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
          out.push([
            (e[0] * x + e[4] * y + e[8] * z + e[12]) * n.scale + n.offset[0],
            (e[1] * x + e[5] * y + e[9] * z + e[13]) * n.scale + n.offset[1],
            (e[2] * x + e[6] * y + e[10] * z + e[14]) * n.scale + n.offset[2],
          ]);
        }
      });
      return out;
    } finally {
      disposeModel(root);
    }
  }

  const bodyPts = await partPoints('body');
  const headPts = await partPoints('head_neutral');
  if (!bodyPts.length || !headPts.length) throw new Error('Missing body or head_neutral asset points.');

  const [bylo, byhi] = ext(bodyPts, 1);
  const neckBand = bodyPts.filter((v) => v[1] >= byhi - (byhi - bylo) * args.neckFrac);
  const [nx0, nx1] = ext(neckBand, 0);
  const [nz0, nz1] = ext(neckBand, 2);
  const neckLocalX = (nx0 + nx1) / 2;
  const neckLocalZ = (nz0 + nz1) / 2;

  const [hylo, hyhi] = ext(headPts, 1);
  const headBand = headPts.filter((v) => v[1] >= hyhi - (hyhi - hylo) * args.headTopFrac);
  const [hx0, hx1] = ext(headBand, 0);
  const [hz0, hz1] = ext(headBand, 2);
  const headLocalX = (hx0 + hx1) / 2;
  const headLocalZ = (hz0 + hz1) / 2;

  const bp = p.placements.body || { position: [0, 0, 0.725], rotation: [0, 0, 0], scale: 1 };
  const hp = p.placements.head || { position: [0, 0, 1.3], rotation: [0, 0, 0], scale: 1 };
  const scale = args.scale !== null && Number.isFinite(args.scale) ? args.scale : hp.scale;
  const z = args.z !== null && Number.isFinite(args.z) ? args.z : hp.position[2];

  // Three.js Y-up -> Blender Z-up: blender_x = three_x, blender_y = -three_z, blender_z = three_y
  const neckWorldX = bp.position[0] + bp.scale * neckLocalX;
  const neckWorldY = bp.position[1] - bp.scale * neckLocalZ;
  const neckWorldZ = bp.position[2] + bp.scale * byhi;

  const round6 = (n) => Math.round(n * 1e6) / 1e6;
  const newX = round6(neckWorldX - scale * headLocalX);
  // Apply small backward bias (Blender +Y) because upper-head bbox center sits slightly in front of the neck pivot.
  const newY = round6(neckWorldY - scale * (-headLocalZ) + args.backBias);
  const curHeadWorldX = hp.position[0] + hp.scale * headLocalX;
  const curHeadWorldY = hp.position[1] + hp.scale * (-headLocalZ);

  const report = {
    character: args.target,
    dryRun: args.dryRun,
    neckWorld: [round6(neckWorldX), round6(neckWorldY), round6(neckWorldZ)],
    before: { position: hp.position, scale: hp.scale, headBandWorldXY: [round6(curHeadWorldX), round6(curHeadWorldY)] },
    deltaCm: {
      x: round6((neckWorldX - curHeadWorldX) * 100),
      y: round6((neckWorldY - curHeadWorldY) * 100),
    },
    after: { position: [newX, newY, round6(z)], rotation: hp.rotation || [0, 0, 0], scale: round6(scale) },
  };

  if (!args.dryRun) {
    await updateCharacter(folder, (q) => {
      const placed = cleanPlacement(report.after);
      q.placements.head = placed;
      q.placements.hair = structuredClone(placed);
    }, { snapshot: true });
  }
  console.log(JSON.stringify(report, null, 2));
}

main().catch((e) => { console.error(e.message); process.exitCode = 1; });
