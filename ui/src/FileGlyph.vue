<script setup lang="ts">
defineProps<{ kind: string }>()
</script>

<template>
  <svg class="file-glyph" viewBox="0 0 24 24" shape-rendering="crispEdges" aria-hidden="true">
    <g v-if="kind === 'mobi' || kind === 'book'">
      <path fill="currentColor" d="M5 1h16v22H4v-1H2V3h1V2h2z" />
      <path fill="#8243e9" d="M5 3h14v13H5v1H4V4h1z" />
      <path fill="#bb8bff" d="M6 3h2v13H6z" />
      <path fill="#ffdb38" d="M11 3h5v9h-1v-1h-1v-1h-1v1h-1v1h-1z" />
      <path fill="#fffdf1" d="M5 18h14v3H5v-1H4v-1h1z" />
    </g>
    <g v-else-if="kind === 'image' || kind === 'png' || kind === 'jpeg'">
      <path v-if="kind === 'image'" fill="currentColor" d="M0 7h20v16H0z" />
      <path v-if="kind === 'image'" fill="#fff8e8" d="M2 9h16v12H2z" />
      <g :transform="kind === 'image' ? 'translate(2 0)' : 'translate(0 2)'">
        <path fill="currentColor" d="M1 1h21v18H1z" />
        <path fill="#fffef6" d="M3 3h17v14H3z" />
        <path :fill="kind === 'jpeg' ? '#ff9984' : '#60d8ff'" d="M4 4h15v12H4z" />
        <path fill="#ffdd1d" d="M14 5h3v1h1v2h-1v1h-3V8h-1V6h1z" />
        <path fill="currentColor" d="M4 12h1v-2h2V8h3v2h2v2h2v-1h2v-1h1v1h2v5H4z" />
        <path fill="#1cdb9d" d="M4 14h2v-2h2v-2h1v2h2v2h2v2H4z" />
        <path fill="#fffcf1" d="M8 10h1v1H8zM7 11h3v1H7z" />
        <path fill="#94e33e" d="M13 16v-2h2v-1h1v-1h1v1h2v3z" />
      </g>
    </g>
    <g v-else>
      <path fill="currentColor" d="M3 0h12v1h2v2h2v2h2v19H3z" />
      <path fill="#fffef5" d="M5 2h9v5h5v15H5z" />
      <path fill="#a5beea" d="M16 3h1v1h1v1h-2zM5 20h14v2H5z" />
      <g v-if="kind === 'md'">
        <path fill="#2554f8" d="M1 8h21v11H1z" />
        <path
          fill="white"
          d="M3 10h2v1h1v1h1v1h1v-1h1v-1h1v-1h2v7h-2v-4H9v1H8v1H7v-1H6v-1H5v4H3zM16 10h2v4h2v1h-1v1h-1v1h-2v-1h-1v-1h-1v-1h2z"
        />
      </g>
      <g v-else-if="kind === 'docx'">
        <path fill="#4288ff" d="M7 6h5v1H7zM9 9h8v1H9zM9 12h8v1H9zM9 15h8v1H9z" />
        <path fill="#164fea" d="M0 8h14v12H0z" />
        <path fill="white" d="M2 11h2v4h1v-2h1v-1h2v1h1v2h1v-4h2v4h-1v3H8v-2H6v2H3v-3H2z" />
      </g>
      <g v-else-if="kind === 'html'">
        <path fill="#ff542d" d="M1 8h22v11H1z" />
        <path
          fill="white"
          d="M6 10h2v2H6v1H5v1h1v1h2v2H6v-1H4v-1H3v-3h1v-1h2zM16 10h2v1h2v1h1v3h-1v1h-2v1h-2v-2h2v-1h1v-1h-1v-1h-2zM12 10h2v3h-1v2h-1v2h-2v-3h1v-2h1z"
        />
      </g>
      <g v-else-if="kind === 'pdf'">
        <path fill="#ee3f39" d="M1 8h22v11H1z" />
        <path
          fill="white"
          fill-rule="evenodd"
          d="M3 10h5v5H5v2H3zM5 12v1h1v-1zM9 10h4v1h1v5h-1v1H9zM11 12v3h1v-3zM15 10h6v2h-4v1h3v2h-3v2h-2z"
        />
      </g>
      <path v-else fill="currentColor" d="M7 9h10v2H7zM7 13h10v2H7zM7 17h6v2H7z" />
    </g>
  </svg>
</template>
