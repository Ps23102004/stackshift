(function(root, factory){
  if (typeof module === 'object' && module.exports){
    module.exports = factory();
  } else {
    root.StackShiftApi = factory();
  }
})(typeof self !== 'undefined' ? self : this, function(){

  function request(url){
    return fetch(url).then(function(r){
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  function board(refresh){
    return request('/api/board' + (refresh ? '?refresh=1' : ''));
  }

  return { board: board };
});
