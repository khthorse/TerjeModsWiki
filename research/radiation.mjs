// Inputs are resolved game values. Settings use the full Radiation.* keys.
const unit = x => Math.min(1, Math.max(0, x));

export function areaPower({inner, outer, height, power}, distanceXZ, relativeY) {
  if (relativeY < height[0] || relativeY > height[1] || distanceXZ >= outer) return 0;
  return distanceXZ <= inner ? power : power * (outer - distanceXZ) / (outer - inner);
}

export function nearby(objects, radius, limit) {
  if (radius <= 0 || limit <= 0) return 0;
  return objects.reduce((best, {buffer, distance}) =>
    Math.max(best, buffer * unit(1 - distance / radius)), 0) / limit;
}

export function protection(slots, power, equipped = {}, radres = 0) {
  let sum = 0, total = 0;
  for (const [name, {weight, below, values}] of Object.entries(slots)) {
    const base = power < 0 ? 0 : values[below.findIndex(x => power < x)] ?? 0;
    sum += weight * unit(base + (equipped[name] ?? 0));
    total += weight;
  }
  const p = unit(sum / Math.max(1, total));
  return unit(p + (1 - p) * radres);
}

export function exposure({settings, slots, sources}, {
  area = 0, rain = 0, snow = 0, roof = false, objects = [], buffer = 0,
  seconds = sources.seconds, equipped, radres, absolute = false, mask = false
}) {
  const get = key => settings['Radiation.' + key];
  const limit = get('ZonePowerRadLimit');
  const power = Math.max(0, area,
    roof ? 0 : Math.max(rain, snow) * get('RadioactiveRainPower'),
    nearby(objects, get('NearestObjectsTransferRadius'), limit) * get('NearestObjectsTransferThreshold'));
  const rate = power * get('AreasPowerMod');
  const raw = Math.max(0, Math.min(rate * seconds, rate * limit - buffer));
  const blocked = absolute ? 1 : protection(slots, power, equipped, radres);
  return {
    power, blocked,
    buffer: Math.min(sources.bufferMax, buffer + raw * (1 - blocked)),
    filterRequest: mask && power > 0 ? Math.max(0, get('ZoneGasMaskFilterConsumption')) * seconds : 0
  };
}

// One direction, before receiver protection. The donor retains its buffer.
export function contact(settings, donor, receiver, seconds, quantity = 1, isolation = 0) {
  return Math.max(0, Math.min(donor * settings['Radiation.TransferThreshold'] - receiver,
    settings['Radiation.TransferPerSecond'] * seconds * quantity * unit(1 - isolation)));
}

export function meter(device, intensity) {
  const value = Math.min(device.limit, Math.max(0, intensity * device.scale));
  return {value: Math.trunc(value), sound: value < 1 ? null : Math.trunc(value / device.limit * 3)};
}
