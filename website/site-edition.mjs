// Stable profile keys remain backward-compatible. The preview build replaces only this edition constant.
export const edition = "release";
export const storageKey = (key, channel = edition) => channel === "development" ? "dev-" + key : key;
