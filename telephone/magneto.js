// Le magnétophone : recopie le micro tel quel (sans réduction de bruit), par blocs de 4096 échantillons.
class Magneto extends AudioWorkletProcessor {
  constructor() {
    super();
    this.bloc = new Float32Array(4096);
    this.n = 0;
  }
  process(entrees) {
    const voie = entrees[0] && entrees[0][0];
    if (voie) {
      for (let i = 0; i < voie.length; i++) {
        this.bloc[this.n++] = voie[i];
        if (this.n === this.bloc.length) {
          this.port.postMessage(this.bloc, [this.bloc.buffer]);
          this.bloc = new Float32Array(4096);
          this.n = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("magneto", Magneto);
