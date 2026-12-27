import {banks} from "./banks.js?v=delivery3";
import {mist} from "./mist.js?v=delivery3";

export const vertex = `#version 300 es
    out vec2 uv;
    void main() {
      vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
      uv = vec2(p.x, 1.0 - p.y);
      gl_Position = vec4(2.0 * p - 1.0, 0.0, 1.0);
    }`;

export const fragment = `#version 300 es
    precision highp float;
    precision highp int;
    precision highp sampler2D;
    precision highp sampler3D;
    uniform sampler2D terrain;
    uniform sampler2D shade;
    uniform sampler2D valley;
    uniform sampler3D eddies;
    uniform float time;
    uniform vec3 camera; // world X and height, zoom
    uniform vec2 aim; // plate pixels to the right and down
    in vec2 uv;
    out vec4 colour;
    float pixelAngle = 1./7160.;
${banks}
${mist}
    // The plan-view map records the highest point of rock in each cell.
    float clearance(vec3 p, float height) {
      return smoothstep(0.,13.,p.z-(height*690.-400.));
    }

    float extinction(vec3 p) {
      float ground = textureLod(valley,cell(p.xy),0.).r;
      float facing, front, fringe;
      return mist(p,true,facing,front,fringe).x*clearance(p,ground);
    }

    // Intersect the moved ray with the original camera's depth map. Probe
    // the buttress and ridges near to far so a newly overlapping cliff can
    // hide the mist. Refine each candidate using its actual measured depth.
    vec2 rockUV(vec2 base) {
      if (all(equal(camera.xy,vec2(0.)))) return base;
      vec2 shift = 7160.*vec2(camera.x,-camera.y)/vec2(1920.,1460.);
      const float layers[5] = float[5](1825.,3100.,3650.,4200.,4800.);
      vec2 fallback = base;
      float farthest = 0.;
      for (int i=0; i<5; ++i) {
        vec2 sampleUV = base+shift*(1./layers[i]-1./5300.);
        float d = textureLod(terrain,sampleUV,0.).r*12750.;
        if (d > farthest) {
          farthest = d;
          fallback = sampleUV;
        }
        if (abs(d-layers[i]) > 350.) continue;
        vec2 hit = base+shift*(1./d-1./5300.);
        if (abs(textureLod(terrain,hit,0.).r*12750.-d) <= 150.) return hit;
      }
      // A strip revealed behind a cliff has no original first hit.
      return fallback;
    }

    // A downsampled pixel may cover several camera texels. On a single slope
    // keep the center hit. At a cliff retain both rock depths and weight
    // the two ray endings by the visible area of each surface.
    vec2 surfaces(vec2 uv, vec2 size, vec2 halfSize, out vec2 through) {
      vec2 offset = .95*halfSize/size;
      float center = textureLod(terrain,uv,0.).r*12750.;
      through = vec2(0.,1.);
      // At native resolution each ray ends on its own depth sample.
      if (halfSize.x <= .501) return vec2(center);
      vec4 corners = 12750.*vec4(
        textureLod(terrain,uv-offset,0.).r,
        textureLod(terrain,uv+offset,0.).r,
        textureLod(terrain,uv-vec2(offset.x,-offset.y),0.).r,
        textureLod(terrain,uv+vec2(offset.x,-offset.y),0.).r);
      vec2 low = min(corners.xy,corners.zw), high = max(corners.xy,corners.zw);
      float front = min(center,min(low.x,low.y));
      float back = max(center,max(high.x,high.y));
      // The depth map is quantized in 50 metre bins.
      if (back-front < 125.) return vec2(center);

      vec2 pixel = uv*size;
      vec2 lo = max(vec2(0.),pixel-halfSize);
      vec2 hi = min(size,pixel+halfSize);
      float area = 0.;
      for (int y=int(lo.y);y<int(ceil(hi.y));++y) {
        for (int x=int(lo.x);x<int(ceil(hi.x));++x) {
          vec2 texel = vec2(x,y);
          vec2 overlap = min(texel+1.,hi)-max(texel,lo);
          float depth = texelFetch(terrain,ivec2(x,y),0).r*12750.;
          if (abs(depth-front) < abs(depth-back)) area += overlap.x*overlap.y;
        }
      }
      float cover = clamp(area/((hi.x-lo.x)*(hi.y-lo.y)),0.,1.);
      through = vec2(cover,1.-cover);
      return vec2(front,back);
    }

    // A fixed sensor sample per pixel. Independent channels from the
    // same integer hash supply an approximately normal luminance error.
    float sensor(ivec2 pixel) {
      uint key = uint(pixel.x)+4096u*uint(pixel.y);
      key = (key ^ (key >> 16u)) * 0x7feb352du;
      key = (key ^ (key >> 15u)) * 0x846ca68bu;
      key ^= key >> 16u;
      uvec3 taps = (uvec3(key) >> uvec3(0,10,20)) & uvec3(1023);
      return (float(taps.x+taps.y+taps.z)-1534.5)/512.;
    }

    void main() {
      colour = vec4(0.);
      const vec2 frame = vec2(1920.,1460.);
      vec2 base = uv;
      if (camera.z != 1. || any(notEqual(aim,vec2(0.))))
        base = .5+(uv-.5-aim/frame)/camera.z;
      vec2 pixel = base*frame;
      vec2 size = vec2(textureSize(terrain,0));
      vec2 halfSize = .5*fwidth(uv*size)/camera.z;
      pixelAngle = (3840./7160.)*halfSize.x/size.x;
      if (pixel.y < 875.-abs(camera.y)) return;
      vec2 through;
      vec2 depth = surfaces(clamp(rockUV(base),0.,1.),size,halfSize,through);
      if (depth.y <= 3160.) return;
      // The terrain camera tracks the same point 5300 m down the valley.
      vec2 slope = vec2(pixel.x-960.,956.-pixel.y)/7160.-camera.xy/5300.;
      // Split the depth cells where the wind turns over the pass. Fade
      // the split continuously into the surrounding air, keeping the
      // endpoints of the original intervals fixed on both sides.
      const float strideM = 24.;
      vec2 pass = camera.xy+4140.*slope;
      float refine = smoothstep(-101.,-16.,pass.x)*(1.-smoothstep(126.,210.,pass.x))
                   * smoothstep(-182.,-122.,pass.y)*(1.-smoothstep(-58.,-40.,pass.y));
      // Skip the dry approach without changing the phase of the steps.
      vec2 lo = camera.xy+min(slope*3160.,slope*4040.);
      float first = lo.x < -11. ? 3160. : 3180.+407.*smoothstep(-303.,48.,lo.x);
      float highest = top(vec3(lo.x,4040.,0.),false)+90.;
      if (lo.x >= 242. || lo.y >= highest) first = 4050.;
      if (depth.y <= first) return;
      const vec3 west = normalize(vec3(-.64,.845,.24));
      for (int i=2*int((first-3160.)/strideM);i<154;) {
        float d = 3160.+strideM*float(i>>1);
        float split = (d >= 4048. && d < 4336.) ? 12.*refine : 0.;
        float span = strideM;
        if (split > .01) {
          if ((i & 1) == 0) span = split;
          else {
            d += split;
            span -= split;
          }
          ++i;
        } else i += 2;
        if (d >= depth.y || colour.a > .986) break;
        vec2 lengthM = clamp(depth-d,0.,span);
        vec2 gap = depth-d-.5*lengthM;
        d += .5*lengthM.y;
        vec3 p = vec3(camera.x+slope.x*d,d,camera.y+slope.y*d);
        if (p.z >= 33.) break;
        float facing, front, fringe;
        vec4 cloud = mist(p,false,facing,front,fringe);
        if (cloud.x <= 0.) continue;
        vec2 index = cell(p.xy);
        vec3 relief = textureLod(valley,index,0.).rgb;
        cloud.x *= clearance(p,relief.r);
        if (cloud.x <= 0.) continue;
        // The two paths share density and lighting, but each stops at
        // its own wall. Update transmittance before combining radiance.
        vec2 air = through*(1.-exp(-lengthM*cloud.x*smoothstep(0.,96.,gap)));
        through -= air;

        // The blocker distance sets the penumbra of the 21 degree source.
        float radius = max(2.,.18534*2000.*relief.b);
        float rise = p.z-(relief.g*690.-400.);
        float western = smoothstep(-radius,radius,rise);
        float bowl = max(fringe,throat(p)*smoothstep(3390.,3580.,p.y)*(1.-smoothstep(4450.,4640.,p.y)));
        if (bowl > 0.) {
          // Project the two sides of the western sky onto the ridge at
          // the blocker distance. A narrow saddle may admit only part
          // of the source even when its centre is above the skyline.
          vec2 across = .60*radius*vec2(.797,.604);
          vec2 rim = vec2(textureLod(valley,cell(p.xy-across),0.).g,
                          textureLod(valley,cell(p.xy+across),0.).g);
          vec2 edges = p.z-(690.*rim-400.);
          vec2 visible = smoothstep(-.80*radius,.80*radius,edges);
          float aperture = .46*western+.27*(visible.x+visible.y);
          western = mix(western,aperture,bowl);
        }
        // The diffuse sky remains visible past the edge of the western source.
        float deep = smoothstep(3950.,4110.,p.y);
        float exposure = mix(1.,.69+.34*smoothstep(-1.1,.47,rise/(radius+45.)),deep);
        float shelter = bowl*(1.-western);
        exposure *= 1.+.13*bowl-.53*shelter;
        exposure *= 1.-.22*fringe*shelter;
        float overlap = bowl*smoothstep(3670.,3850.,p.y)*(1.-smoothstep(4390.,4630.,p.y));
        float cap = max(cloud.y,0.);
        // Under a curling lip the bank also screens the side of the
        // diffuse sky. The overhang ends in the clear air below the curl.
        float overhang = max(0.,cap-cloud.z);
        // The water above a droplet scatters some of the skylight away.
        // Local optical depth carries this shadow inside a thick fold.
        float waterDepth = cloud.w*cap*cloud.x;
        float vault = exp(-.025*cap-.019*overhang-.67*waterDepth);
        float sky = .52*vault + .19*exp(-.014*cap-.018*overhang-117.*cloud.x);
        float slopeLight = 0.;
        float pocket = 0.;
        float rimScatter = 1.;
        if (western > 0.) {
          float nearFog = extinction(p+west*mix(27.+14.*deep,29.,overlap));
          float farFog = extinction(p+west*mix(93.+39.*deep,108.,overlap));
          float path = (49.+22.*deep)*nearFog+(91.+57.*deep)*farFog;
          if (overlap > 0.) {
            // Compare the two sides of a metre-scale filament. The
            // adjacent column of water supplies the light scattered
            // back through it. Isolated spray receives much less.
            vec3 lip = p+vec3(-.76,.86,.51);
            float turn, edge, tail;
            float film = mist(lip,false,turn,edge,tail).x;
            film *= clearance(lip,textureLod(valley,cell(lip.xy),0.).r);
            float gradient = (cloud.x-film)/(.006+cloud.x+film);
            float side = overlap*smoothstep(0.,.17,western);
            slopeLight = side*gradient*inversesqrt(.51+gradient*gradient);
            float support = smoothstep(.001,.018,cloud.x+.36*film)
                          * smoothstep(3.,24.,cloud.z+cap);
            rimScatter = mix(1.,.21+.65*support,overlap);
            path = mix(path,9.*film+55.*nearFog+110.*farFog,overlap);
            pocket = side*(1.-exp(-24.*film-24.*nearFog-.40*path));
            exposure *= 1.-.36*pocket;
          }
          float tau = mix(9.+3.*deep,3.,overlap)*cloud.x + path;
          // Adjacent billows also occlude the diffuse western hemisphere.
          // Fade this contribution smoothly as the rock hides the source.
          float gapLight = bowl*smoothstep(.10,.81,western);
          float scattered = mix(.39+.61*exp(-1.24*path),
                                .23+1.10*exp(-1.58*path),gapLight);
          float nearSky = 1.-.43*bowl*western*(1.-exp(-path));
          exposure *= mix(nearSky,mix(1.,scattered,smoothstep(0.,.17,western)),deep);
          western *= exp(-1.58*tau);
          sky += (.52+.23*bowl)*western*exp(-.60*tau-.014*cap);
          // Only a thin edge with a clear path to the western sky can
          // transmit this grazing light across the crest.
          sky += overlap*rimScatter*(.19+.51*front)*western*exp(-.077*cap-46.*nearFog);
        }

        // The small solar disk clears a different part of the terrain.
        float blocker = textureLod(shade,index,0.).r*690.-400.;
        float r = max(1.4,.00465*(5280.-d));
        float sun = smoothstep(-r,r,p.z-blocker);
        float opening = smoothstep(-436.,-27.,p.z-blocker);
        // Denser curls shade the droplets immediately below them.
        if (cap < 51. || (deep > 0. && cap < 127.)) {
          // Look up through the lip near the crest, then out through the
          // front of the bank from inside the hollow. The same overhead
          // curl screens a wider patch of sky as the column thickens.
          float hollow = deep*smoothstep(21.,66.,cap);
          float ceiling = extinction(p+vec3(-7.,5.,14.)+hollow*vec3(-6.,-22.,14.));
          if (cap < 51.) {
            float veil = extinction(p+vec3(-33.,7.,31.));
            float surface = 1.-cloud.w*smoothstep(28.,51.,cap);
            surface *= 1.-mix(bowl,1.,deep)*smoothstep(36.,51.,cap);
            sky *= exp(-surface*((30.+24.*overlap)*ceiling+(47.+17.*overlap)*veil));
            float glancing = exp(-(.049-.021*cloud.w)*cap-54.*ceiling-61.*veil);
            float crest = front*rimScatter*(.19+.31*western)*exp(-.080*cap);
            sky += surface*(.32-.14*deep+.26*cloud.w-.13*shelter+crest)*glancing;
          }
          // Deep in the bank, light leaks in from the valley between
          // successive lobes. Only the diffuse component reaches this far.
          float openingSky = .46*exp(-.011*cap-147.*ceiling-48.*cloud.x);
          sky += hollow*(1.-smoothstep(91.,127.,cap))*(openingSky-.68*sky);
        }
        // Local scattering catches the upper windward rim of each curl.
        // Its underside receives only light scattered by nearby droplets.
        exposure *= 1.-front*.43*(1.-exp(-.032*cap-.058*overhang));
        float rimLight = 1.-.51*shelter;
        sky = exposure*(sky*exp(1.87*rimLight*facing+slopeLight)+.17*rimLight*max(0.,facing));
        // Gradually limit the combined radiance where both faces catch
        // the same light. Retain variation in the brightest filaments.
        sky /= 1.+.13*overlap*sky;

        // A mountain can hide the entire solar disk while leaving the broad
        // western sky visible. Integrate indirect light in linear space. The
        // vault and western gap have separate limits on their radiance, so
        // a highly exposed patch of mist in shade cannot glow like the sun.
        float stand = smoothstep(8.,98.,p.z-(relief.r*690.-400.));
        float ambient = (1.-.24*shelter)*(1.-.19*pocket);
        vec3 multiple = mix(vec3(.079,.087,.117),vec3(.110,.102,.112),opening);
        float dome = sky/(.55+sky);
        float fill = (.81+.19*stand)*(.86+.14*opening);
        vec3 scatteredSky = dome*fill*vec3(.248,.238,.242);
        // Western sky luminance is about 9.5% of direct solar irradiance.
        // Water between adjacent billows has already attenuated this term.
        float glancing = western*stand*(.21+.79*vault)*(.24+.76*dome)*(1.-.51*fringe);
        vec3 rim = glancing*vec3(.149,.097,.065);
        vec3 direct = sun*vault*vec3(1.52,.85,.39);
        vec3 light = ambient*multiple+scatteredSky+rim+direct;
        colour += vec4(light,1.)*(air.x+air.y);
      }
      // Convert accumulated radiance to the page's sRGB space once per
      // pixel. Browser compositing expects premultiplied display values.
      if (colour.a <= 0.) return;
      vec3 linear = clamp(colour.rgb/colour.a,vec3(0.),vec3(1.));
      vec3 display = mix(12.92*linear,1.055*pow(linear,vec3(1./2.4))-.055,
                         greaterThan(linear,vec3(.0031308)));
      colour.rgb = colour.a*display;
      // The still carries sensor grain. Restore only the variance lost
      // as the moving, premultiplied cloud obscures that exposure.
      float a = clamp(colour.a,0.,1.);
      float grain = sensor(ivec2(gl_FragCoord.xy)) * (.82/255.) * sqrt(a*(2.-a));
      colour.rgb = clamp(colour.rgb+grain, vec3(0.), vec3(a));
    }`;
