import type { SsuDashboardSnapshot } from '../hooks/useStudyProgress';
import type { NovaStatus } from '../../types/nova';
import { AUTONOMY_LEVELS } from '../data/autonomyLevels';
import { FEATURE_GROUPS } from '../data/featureGroups';

function pct(done: number, total: number, floor = 0): number {
  if (!total) return floor;
  return Math.max(floor, Math.min(100, Math.round((done / total) * 100)));
}

function bridgeOk(status: NovaStatus): boolean {
  return status.health?.bridge === 'online';
}

function dbOk(status: NovaStatus): boolean {
  const db = status.health?.database;
  return db === 'online' || db === 'syncing';
}

/** Map live SSU + infra signals → autonomy level readiness (0–100). */
export function deriveAutonomyProgress(
  snapshot: SsuDashboardSnapshot | null,
  status: NovaStatus,
  lastVoiceError?: string | null,
): Record<string, number> {
  const summary = snapshot?.progress?.summary;
  const biz = pct(summary?.business?.done ?? 0, summary?.business?.total ?? 107, 10);
  const search = pct(summary?.search?.done ?? 0, summary?.search?.total ?? 37, 5);
  const emotion = pct(summary?.emotion?.done ?? 0, summary?.emotion?.total ?? 20, 5);
  const reception = pct(summary?.reception?.done ?? 0, summary?.reception?.total ?? 20, 0);
  const voiceOk = bridgeOk(status) && !lastVoiceError;

  const levels: Record<string, number> = {};
  for (const level of AUTONOMY_LEVELS) {
    const key = `level_${level.level}`;
    switch (level.level) {
      case 0:
        levels[key] = bridgeOk(status) && dbOk(status) ? 90 : 55;
        break;
      case 1:
        levels[key] = Math.round(biz * 0.6 + search * 0.4);
        break;
      case 2:
        levels[key] = Math.min(85, 40 + Math.floor((snapshot?.breadcrumbs?.entries?.length ?? 0) / 2));
        break;
      case 3:
        levels[key] = summary?.vision?.done ? pct(summary.vision.done, summary.vision.total ?? 1, 8) : 8;
        break;
      case 4:
        levels[key] = voiceOk ? 72 : lastVoiceError ? 45 : 58;
        break;
      case 5:
        levels[key] = Math.round(biz * 0.7 + search * 0.3);
        break;
      case 6:
        levels[key] = Math.round(reception * 0.65 + emotion * 0.35);
        break;
      case 7:
        levels[key] = Math.min(35, 12 + Math.floor((summary?.sandbox?.posts_approved ?? 0) * 4));
        break;
      case 8:
        levels[key] = Math.round(reception * 0.5 + biz * 0.2);
        break;
      default:
        levels[key] = level.defaultProgress;
    }
  }
  return levels;
}

export function deriveFeatureProgress(
  snapshot: SsuDashboardSnapshot | null,
  status: NovaStatus,
): Record<string, number> {
  const summary = snapshot?.progress?.summary;
  const emotion = pct(summary?.emotion?.done ?? 0, summary?.emotion?.total ?? 20, 5);
  const reception = pct(summary?.reception?.done ?? 0, summary?.reception?.total ?? 20, 0);
  const biz = pct(summary?.business?.done ?? 0, summary?.business?.total ?? 107, 10);
  const search = pct(summary?.search?.done ?? 0, summary?.search?.total ?? 37, 5);
  const vision = summary?.vision?.done
    ? pct(summary.vision.done, summary.vision.total ?? 1, 5)
    : 5;

  const out: Record<string, number> = {};
  for (const group of FEATURE_GROUPS) {
    switch (group.id) {
      case 'intelligence':
        out[group.id] = Math.round(emotion * 0.4 + reception * 0.35 + vision * 0.25);
        break;
      case 'connectivity':
        out[group.id] = Math.round(search * 0.5 + biz * 0.3);
        break;
      case 'mobile':
        out[group.id] = bridgeOk(status) ? 78 : 40;
        break;
      default:
        out[group.id] = 25;
    }
    for (const item of group.items) {
      if (item.id === 'fg_eq') out[item.id] = Math.round(emotion * 0.45 + reception * 0.55);
      else if (item.id === 'fg_multi') out[item.id] = vision;
      else if (item.id === 'fg_bi') out[item.id] = Math.round(biz * 0.6 + reception * 0.4);
      else if (item.id === 'fg_scrape') out[item.id] = search;
      else if (item.id === 'fg_pwa') out[item.id] = bridgeOk(status) ? 85 : 35;
      else if (item.id === 'fg_glass') out[item.id] = 80;
      else out[item.id] = out[group.id] ?? 25;
    }
  }
  return out;
}

export function mergeItemProgress(
  featureDerived: Record<string, number>,
  autonomyDerived: Record<string, number>,
): Record<string, number> {
  const merged: Record<string, number> = { ...featureDerived };
  for (const level of AUTONOMY_LEVELS) {
    const levelVal = autonomyDerived[`level_${level.level}`] ?? level.defaultProgress;
    for (const item of level.items) {
      merged[item.id] = Math.round(levelVal * 0.85 + (merged[item.id] ?? levelVal) * 0.15);
    }
  }
  return merged;
}
