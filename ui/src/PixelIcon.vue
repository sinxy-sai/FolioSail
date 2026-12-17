<script setup lang="ts">
const paths = {
  swap: 'M10 0h2v2h2v2h2v2h-2v2h-2v2h-2V7h2V6H1V4h11V3h-2zM6 6H4v2H2v2H0v2h2v2h2v2h2v-3H4v-1h11v-2H4V9h2z',
  book: 'M0 2h6v1h4V2h6v12h-6v1H6v-1H0zM2 4v8h4v1h1V5H6V4zM9 5v8h1v-1h4V4h-4v1z',
  time: 'M5 1h7v1h2v2h1v2h1v5h-1v2h-2v2h-2v1H5v-1H3v-2H1v-2h2v1h2v2h6v-1h1v-1h1v-2h1V6h-1V5h-1V4h-2V3H6v1H4v2h2v2H0V2h2v2h1V3h2zM7 5h2v4h3v2H7z',
  gear: 'M6 0h4v2h2V1h2v1h1v2h-1v2h2v4h-2v2h1v2h-1v1h-2v-1h-2v2H6v-2H4v1H2v-1H1v-2h1v-2H0V6h2V4H1V2h1V1h2v1h2zM6 5v1H5v4h1v1h4v-1h1V6h-1V5z',
  terminal: 'M1 1h14v1h1v12h-1v1H1v-1H0V2h1zM2 3v10h12V3zM3 5h2v1h1v1h1v2H6v1H5v1H3V9h2V7H3zM8 9h5v2H8z',
  plus: 'M7 1h2v6h6v2H9v6H7V9H1V7h6z',
  bolt: 'M7 0h7v2h-1v2h-1v2h3v2h-2v2h-2v2H9v2H7v2H4v-3h1v-3H1V8h1V6h1V4h2V2h2z',
  folder: 'M1 2h6v1h1v1h7v1h1v9h-1v1H1v-1H0V3h1zM2 4v3h12V6H7V5H6V4zM2 8v5h12V8z',
  arrow: 'M9 2h2v2h2v2h2v1h1v2h-1v1h-2v2h-2v2H9v-2h1v-2h2V9H0V7h12V6h-2V4H9z',
  addFile: 'M1 0h9v1h1v1h1v1h1v1h1v3h-2V6H8V2H3v12h4v2H1zM11 8h2v3h3v2h-3v3h-2v-3H8v-2h3z',
  search:
    'M3 1h6v1h2v2h1v5h-1v2h2v1h1v1h2v3h-3v-2h-1v-1h-1v-2H9v1H3v-1H1V9H0V4h1V2h2zM3 3v1H2v5h1v1h6V9h1V4H9V3z',
  close:
    'M2 2h2v1h1v1h1v1h1v1h2V5h1V4h1V3h1V2h2v3h-2v1h-1v1h-1v2h1v1h1v1h2v3h-2v-1h-1v-1h-1v-1H9v-1H7v1H6v1H5v1H4v1H2v-3h2v-1h1V9h1V7H5V6H4V5H2z',
}
defineProps<{ name: keyof typeof paths }>()
</script>

<template>
  <svg
    class="pixel-icon"
    viewBox="0 0 16 16"
    fill="currentColor"
    shape-rendering="crispEdges"
    aria-hidden="true"
  >
    <path :d="paths[name]" fill-rule="evenodd" />
  </svg>
</template>
