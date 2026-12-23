/**
 * Desktop/Electron API stub for diagram plugins (draw.io / Excalidraw / WiseMapping).
 * On web hosts all plugin IPC methods are undefined so existing optional-chaining
 * paths degrade gracefully (desktopOnly / missingBundle UI).
 */
export type MarkDesktopApi = {
  getPlatform?: () => Promise<'web' | 'darwin' | 'win32' | 'linux'>
  windowClose?: () => void
  getExcalidrawIndexUrl?: () => Promise<null | string>
  getDrawioIndexUrl?: () => Promise<null | string>
  getWisemappingIndexUrl?: () => Promise<null | string>
  [key: string]: unknown
}

const stub: MarkDesktopApi = {
  getPlatform: async () => 'web',
  windowClose: () => {
    /* no-op on web */
  },
}

/**
 * Mutable desktop API surface. Hosts that embed plugin bundles can assign
 * additional methods (openDrawioStandalone, etc.) onto this object.
 */
export const desktopApi: MarkDesktopApi = stub

/** @deprecated Prefer desktopApi; kept for gradual migration */
export function getDesktopApi(): MarkDesktopApi {
  return desktopApi
}
