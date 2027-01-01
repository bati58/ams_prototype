// Grading scale for offline department reviews and reports.
const Policy = (() => {
  const scale = [
    [90,'A+',4],[85,'A',4],[80,'A−',3.75],[75,'B+',3.5],[70,'B',3],
    [65,'B−',2.75],[60,'C+',2.5],[50,'C',2],[45,'C−',1.75],[40,'D',1],[0,'F',0]
  ];
  function grade(total){
    if(!Number.isFinite(total)||total<0||total>100)return null;
    const [,letter,points]=scale.find(([min])=>total>=min);
    return {letter,points};
  }
  return {grade,scale};
})();
if(typeof module!=='undefined')module.exports=Policy;
