// Menu and Logo pages: no animation at all, everything shows straight away.
document.head.insertAdjacentHTML('beforeend', `<style>
  #work *, #work *::before, #work *::after,
  #promise *, #promise *::before, #promise *::after {
    animation: none !important;
    transition: none !important;
  }
  /* headings that used to rise or fade in */
  #work [data-8b-motion], #promise [data-8b-motion] {
    opacity: 1 !important; translate: none !important; transform: none !important; clip-path: none !important;
  }
  #work .work__sheet.is-swapping { opacity: 1 !important; }   /* menu page change */

  /* remove the extra scrolling space the old animation needed */
  @media (min-width: 801px) {
    #work { min-height: 0 !important; padding-block: var(--space-2) !important; }
    #work .work__stage { position: static !important; min-height: 0 !important; padding: 0 !important; }
  }

  /* logo: hide the echo words and keep the big word inside the screen */
  #promise .promise__copy { display: none !important; }
  #promise .promise__word { font-size: min(32vw, 55vh) !important; }
</style>`);