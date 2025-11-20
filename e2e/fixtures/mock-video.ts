/**
 * Mock Video File Generator
 *
 * Creates a minimal valid video file for testing
 * when real poker videos are not available.
 */

/**
 * Creates a minimal mock MP4 file
 *
 * This is a tiny valid MP4 file (not a real video, but valid format)
 * Real testing should use actual poker video files
 */
export function createMockVideoBuffer(): Buffer {
  // Minimal valid MP4 header (ftyp + mdat atoms)
  // This is a 28-byte minimal valid MP4 file
  const ftypBox = Buffer.from([
    0x00, 0x00, 0x00, 0x14, // box size (20 bytes)
    0x66, 0x74, 0x79, 0x70, // 'ftyp'
    0x69, 0x73, 0x6f, 0x6d, // 'isom'
    0x00, 0x00, 0x02, 0x00, // version
    0x69, 0x73, 0x6f, 0x6d, // compatible brand
  ]);

  const mdatBox = Buffer.from([
    0x00, 0x00, 0x00, 0x08, // box size (8 bytes)
    0x6d, 0x64, 0x61, 0x74, // 'mdat'
  ]);

  return Buffer.concat([ftypBox, mdatBox]);
}

/**
 * Creates a mock video file path for testing
 *
 * @param filename - Optional custom filename
 * @returns Path to the mock video file
 */
export function getMockVideoPath(filename: string = 'test_poker.mp4'): string {
  return `./e2e/fixtures/${filename}`;
}

/**
 * Mock video metadata
 */
export const MOCK_VIDEO_METADATA = {
  filename: 'test_poker.mp4',
  mimeType: 'video/mp4',
  size: 28, // bytes
  duration: 0, // seconds (mock has no real content)
};
