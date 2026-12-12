import {Scene} from './scene.js';

function upload(gl,target,bytes,usage=gl.STATIC_DRAW){
  const x=gl.createBuffer();gl.bindBuffer(target,x);gl.bufferData(target,bytes,usage);return x;
}

// Keep independent buffers. One interleaved scene-sized ARRAY_BUFFER + EBO
// triggers costly, repeated index validation for many small VAOs on ANGLE.
function initGeometry(gl,items){
  const attribute=(location,n,type,normalized,stride,offset)=>{
    gl.enableVertexAttribArray(location);
    gl.vertexAttribPointer(location,n,type,normalized,stride,offset);
  };

  for(const o of items){
    const {vertices,indices,n,morph}=o;
    const vao=gl.createVertexArray();
    gl.bindVertexArray(vao);
    upload(gl,gl.ARRAY_BUFFER,vertices);
    attribute(0,4,gl.UNSIGNED_SHORT,false,20,0);
    attribute(1,4,gl.BYTE,true,20,8);
    attribute(2,4,gl.UNSIGNED_BYTE,true,20,12);
    attribute(3,2,gl.HALF_FLOAT,false,20,16);
    const buffers=[];
    if(morph)for(let j=0;j<2;j++){
      buffers.push(upload(gl,gl.ARRAY_BUFFER,12*n,gl.DYNAMIC_DRAW));
      attribute(4+j,3,gl.FLOAT,false,12,0);
    }

    upload(gl,gl.ELEMENT_ARRAY_BUFFER,indices);
    o.buffers=buffers;
    o.type=o.long?gl.UNSIGNED_INT:gl.UNSIGNED_SHORT;
    o.vao=vao;
    o.indices=o.vertices=null;
  }
  gl.bindVertexArray(null);
}
export class World extends Scene {
  constructor(gl,data){
    super(data);
    this.gl=gl;
    initGeometry(gl,this.items);
    this.table=gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D,this.table);
    gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,1536,this.rows);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
    this.material=gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D,this.material);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,this.raw.material.length/4,1,0,gl.RGBA,gl.FLOAT,this.raw.material);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
  }

  uploadShape(o){
    const {gl}=this;
    for(let q=0;q<2;q++){
      gl.bindBuffer(gl.ARRAY_BUFFER,o.buffers[q]);
      gl.bufferSubData(gl.ARRAY_BUFFER,0,o.arrays[q]);
    }
  }
  draw(program,pass,water=false){
    const {gl,mtx}=this;
    const {draws,matrix,cursor}=this.gather(pass,water);
    if(!cursor)return;
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D,this.table);
    gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,1536,Math.ceil(cursor/6144),gl.RGBA,gl.FLOAT,mtx);
    gl.uniformMatrix4fv(program.vp,false,matrix.elements);
    for(const {o,count,first,range} of draws){
      gl.bindVertexArray(o.vao);
      gl.uniform4f(program.origin,...o.offset,first);
      gl.uniform4f(program.stepSize,...o.extent,+o.morph);
      gl.drawElementsInstanced(gl.TRIANGLES,range.len,o.type,range.at,count);
    }
    gl.bindVertexArray(null);
  }
}
