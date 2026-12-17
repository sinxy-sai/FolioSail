<script setup lang="ts">
defineProps<{ dusk?: boolean }>()
</script>

<template>
  <div class="harbor" :class="{ dusk }" aria-hidden="true">
    <div class="water"></div>
    <svg class="sea" viewBox="0 0 320 16" preserveAspectRatio="none" shape-rendering="crispEdges">
      <defs>
        <pattern id="ripples" width="71" height="16" patternUnits="userSpaceOnUse">
          <path
            fill="var(--foam)"
            d="M0 0h19v1H0zM23 0h12v1H23zM44 0h27v1H44zM6 4h9v1H6zM48 3h14v1H48zM34 6h6v1h-6zM64 8h5v1h-5z"
          />
          <path fill="var(--sea-shadow)" d="M0 9h8v1h9v1h4v-1h7V9h9v2h10v1h6v-2h9V9h9v7H0z" />
          <path fill="var(--sea-deep)" d="M2 13h7v1H2zM19 15h13v1H19zM35 12h8v1h-8zM60 12h5v1h-5z" />
          <path fill="var(--water)" d="M14 13h9v1h-9zM50 14h12v1H50z" />
        </pattern>
      </defs>
      <path fill="url(#ripples)" d="M0 0h320v16H0z" />
    </svg>
    <svg class="vista" viewBox="0 0 204 96" preserveAspectRatio="xMaxYMax meet" shape-rendering="crispEdges">
      <defs>
        <g id="cumulus">
          <path fill="var(--cloud)" d="M0 12h4V9h5V6h4V3h4V1h9v2h4v4h4V5h5v2h3v3h5v2h4v2H0z" />
          <path
            fill="var(--cloud-shade)"
            d="M0 14h51v1H42v1H19v-1H0zM9 12h5v-2h4V8h2v3h-3v2H9zM33 10h5v2h-5z"
          />
        </g>
        <path id="gull" fill="#112039" d="M0 0h4v1h2v2h2V1h2V0h4v1h-3v2H9v2H5V3H3V1H0z" />
        <path id="glint" fill="#fffef6" d="M2 0h1v2h2v1H3v2H2V3H0V2h2z" />
        <g id="light">
          <path
            fill="#14233c"
            d="M7 0h2v3h3v2h2v2h-1v7h2v2h-2v7h1v6h1v5H1v-5h1v-6h1v-7H1v-2h2V7H2V5h2V3h3z"
          />
          <path fill="#fffce5" d="M5 16h6v7h1v6h1v4H3v-4h1v-6h1zM5 7h6v6H5z" />
          <path fill="#ff543d" d="M6 4h4v1h2v1H4V5h2zM5 18h6v4H5zM4 26h8v4H4z" />
          <path fill="#ffcf29" d="M6 8h4v4H6z" />
          <path fill="#17182b" d="M7 23h2v2H7zM7 30h2v4H7zM8 7h1v6H8z" />
        </g>
      </defs>
      <!-- The two sets of shore colors share one horizon across the drop zone. -->
      <path
        fill="var(--halo)"
        d="M142 8h15v2h5v3h4v4h3v5h2v15h-2v5h-3v4h-4v3h-5v2h-15v-2h-5v-3h-4v-4h-3v-5h-2V22h2v-5h3v-4h4v-3h5z"
      />
      <path
        fill="var(--sun)"
        d="M143 10h13v2h5v3h4v4h2v5h2v11h-2v5h-2v4h-4v3h-5v2h-13v-2h-5v-3h-4v-4h-2v-5h-2V24h2v-5h2v-4h4v-3h5z"
      />
      <path fill="var(--sun-shadow)" d="M132 36h34v4h-2v4h-3v3h-5v2h-13v-2h-5v-3h-4v-4h-2z" />
      <g class="drift">
        <use href="#cumulus" transform="translate(1 32) scale(.85)" />
        <use href="#cumulus" x="170" y="10" />
        <use href="#cumulus" transform="translate(103 33) scale(.8)" />
        <use href="#cumulus" transform="translate(32 7) scale(.5)" />
      </g>
      <path fill="var(--cloud)" d="M0 48h14v1H0zM100 47h25v1h-25zM182 28h14v1h-14zM21 52h12v1H21z" />
      <use href="#gull" x="24" y="24" />
      <use href="#gull" transform="translate(13 30) scale(.62)" />
      <use href="#gull" x="110" y="16" />
      <use href="#gull" transform="translate(121 23) scale(.56)" />
      <use href="#glint" x="51" y="20" />
      <use href="#glint" x="17" y="56" />
      <use href="#glint" x="94" y="29" />
      <path
        fill="var(--haze)"
        d="M0 76h7v-3h8v-3h4v-4h5v-2h6v3h4v2h6v-6h6v-4h7v6h4v4h7v7h21v-9h6v-4h6v-5h6v4h6v4h8v-4h5v-4h4v-5h8v3h5v4h6v5h20v15H0z"
      />
      <path
        fill="var(--ridge)"
        d="M0 80v-2h14v-3h7v-4h5v2h8v3h9v-6h9v5h9v-4h32v-6h7v4h6v-3h8v5h6v-4h7v-5h7v3h8v4h44v11z"
      />
      <g class="beacon">
        <use href="#light" x="166" y="28" />
        <path
          fill="#14233c"
          d="M136 73h5v-4h5v-4h3v-4h4v-4h4v-2h6v2h4v3h14v-3h5v-6h4v-3h7v3h4v4h4v25h-73v-4h4z"
        />
        <path fill="#12a269" d="M144 71v-1h4v-4h3v-4h4v-4h7v2h3v2h19v-3h4v-6h4v-3h4v3h3v4h5v11h-33v3z" />
        <path fill="#95ed32" d="M144 71h4v-4h6v-2h5v-3h4v1h20v-2h8v-3h3v3h10v4h-17v2h-20v2h-11v2h-6v2h-6z" />
        <path fill="#243752" d="M141 73h9v-2h10v-2h7v-2h23v-2h14v14h-69v-2h6z" />
        <path
          fill="#f57c4d"
          d="M152 72h7v2h-3v3h-5v-2h-5v-1h6zM166 69h11v2h-4v5h-4v-3h-3zM191 67h13v7h-5v-3h-6v4h-3z"
        />
        <path fill="#ffa975" d="M151 72h8v1h-8zM166 69h11v1h-11zM191 67h13v1h-13z" />
        <path fill="#40845f" d="M132 79h7v-3h4v-1h5v2h2v2zM178 79v-3h4v-2h3v4h3v1z" />
      </g>
      <path fill="var(--foam)" d="M120 80h27v1h-27zM135 83h18v1h-18zM171 81h14v1h-14zM188 80h16v1h-16z" />
      <g v-if="!dusk">
        <path fill="#104fd5" d="M38 82h80v3h-7v2H53v-2H38z" />
        <g class="sail">
          <!-- Penna, mast and folded sails -->
          <path fill="#121a2c" d="M73 8h3v2h9v1h7v1h5v3h-5v1h-7v2h-9v49h-3z" />
          <path fill="#ff4c30" d="M76 12h8v1h8v1h-8v2h-8z" />
          <path
            fill="#11192c"
            d="M69 14h4v50H30v-5h3v-3h3v-3h3v-4h3v-3h3v-4h3v-3h3v-4h3v-3h3v-4h3v-3h3v-4h3v-4h3z"
          />
          <path
            fill="#fffef0"
            d="M70 17h1v44H33v-1h3v-3h3v-3h3v-4h3v-3h3v-4h3v-3h3v-4h3v-3h3v-4h3v-3h3v-4h2v-3h2z"
          />
          <path fill="#a8c6ff" d="M67 24h2v31h2v6H37v-2h9v-1h9v-1h7v-4h2v-8h1V34h2z" />
          <path fill="#141c30" d="M76 21h4v3h3v3h3v3h3v3h3v4h3v3h3v4h3v3h3v4h3v3h3v4h3v6H76z" />
          <path fill="#fffdf1" d="M78 24h1v3h3v3h3v3h3v3h2v3h3v3h3v4h3v3h3v4h3v3h3v4h2v1H78z" />
          <path fill="#ffc928" d="M78 33h3v5h2v6h2v6h2v5h20v2h1v3h2v1H78z" />
          <path fill="#ff5334" d="M78 43h2v6h2v6h2v3h24v2h2v1H78z" />
          <path fill="#174de9" d="M55 43h6v2h-2v3h-2v3h-2v2h-7v-2h2v-3h2v-3h3zM47 54h12v1H47z" />
          <path fill="#162037" d="M43 63h3v5h-3zM99 63h3v5h-3zM58 64h24v4H58z" />
          <!-- Painted hull, ports and wake -->
          <path fill="#11192c" d="M27 66h88v4h-3v3h-3v3h-4v3h-4v2H42v-2h-5v-3h-4v-3h-3v-3h-3z" />
          <path fill="#ff5236" d="M32 69h78v2h-3v3h-4v2h-4v2H43v-2h-5v-2h-3v-3h-3z" />
          <path fill="#ff9742" d="M32 69h78v1H32z" />
          <path fill="#d72c38" d="M43 76h56v2H43zM35 72h22v2H35z" />
          <path fill="#fffbe6" d="M41 70h20v2H41zM62 70h3v2h-3z" />
          <path fill="#11192c" d="M71 70h5v5h-5zM81 70h5v5h-5zM91 70h5v5h-5z" />
          <path fill="#9cecff" d="M72 71h3v2h-3zM82 71h3v2h-3zM92 71h3v2h-3z" />
        </g>
        <path
          fill="#f4fffa"
          d="M12 80h9v-2h7v-3h4v2h4v-4h4v3h4v3h9v2h15v1H25v-1H12zM87 81h11v-3h5v-3h4v2h5v-4h4v4h4v2h7v2h-12v2H94v-1h-7zM28 84h15v1H28zM64 86h22v1H64zM78 83h5v1h-5z"
        />
        <path fill="#fff" d="M19 74h4v2h-4zM24 70h2v2h-2zM117 69h3v2h-3zM125 74h3v2h-3z" />
      </g>
      <g v-else>
        <path fill="#372d85" d="M35 82h70v2H35zM49 86h48v1H49z" />
        <g class="sail">
          <path fill="#16162c" d="M28 22h34v3h5v4h5v-4h5v-3h34v47H78v3h-4v3h-9v-3h-5v-3H28z" />
          <path fill="#ff5949" d="M31 25h28v3h6v4h9v-4h6v-3h28v41H76v3H63v-3H31z" />
          <path fill="#19162d" d="M34 17h23v2h7v3h11v-3h7v-2h23v46H80v2h-6v3h-9v-3h-6v-2H34z" />
          <path fill="#fffbe5" d="M37 20h20v2h6v2h5v40h-3v-2h-5v-2H37zM71 24h5v-2h6v-2h20v40H79v2h-5v2h-3z" />
          <path fill="#ffdd8a" d="M63 24h5v40h-3v-2h-2zM71 24h4v38h-1v2h-3z" />
          <path
            fill="#4355ee"
            d="M48 28h5v3h2v4h2v4h2v6h-4v-5H46v5h-4v-6h2v-4h2v-4h2zM49 32v3h-1v2h5v-2h-1v-3z"
            fill-rule="evenodd"
          />
          <path
            fill="#f24334"
            d="M85 27h4v3h8v3h-3v3h-2v3h-2v1h3v2h4v3h-5v-1h-3v-2h-4v2h-3v1h-5v-3h4v-2h3v-1h-2v-3h-2v-3h-3v-3h8zM84 33v3h2v2h2v-2h2v-3z"
            fill-rule="evenodd"
          />
          <path fill="#9aa3bc" d="M42 50h17v2H42zM42 55h13v2H42zM79 50h18v2H79zM79 55h13v2H79z" />
          <path fill="#18192d" d="M90 54h9v20h-3v-3h-3v3h-3z" />
          <path fill="#ffc828" d="M92 56h5v13h-5z" />
        </g>
        <use href="#glint" transform="translate(17 16) scale(2)" />
        <use href="#glint" transform="translate(116 51) scale(2)" />
        <use href="#glint" x="68" y="8" />
      </g>
    </svg>
  </div>
</template>
