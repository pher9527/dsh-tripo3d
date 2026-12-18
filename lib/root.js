/**
 * dsh-tripo3d — inert root row.
 *
 * This row exists so the Host's client-module scan can resolve the package
 * root (`dsh.client` -> lib/client.js). The actual Host plugin is mounted by
 * the sibling `dsh-tripo3d-host` row from ./host.js, mirroring the
 * root-row + capability-row split used by dsh-builtin-browser.
 */
export const name = 'dsh-tripo3d'

export function apply() {}
