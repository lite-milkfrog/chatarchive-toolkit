(() => {
  try {
    document.documentElement.dataset.theme =
      localStorage.getItem('chatarchive-theme') === 'light' ? 'light' : 'dark';
  } catch {
    document.documentElement.dataset.theme = 'dark';
  }
})();
