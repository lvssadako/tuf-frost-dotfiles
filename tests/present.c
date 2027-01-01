// Test a real VK_EXT_headless_surface swapchain on Mesa lavapipe.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
typedef void *H;
typedef uint32_t U;
typedef struct {U type;H next;U flags;} Info;
typedef struct {U width,height;} Extent;
typedef struct {U type;H next;U flags;H app;U layers;H layernames;U count;const char **names;} Inst;
typedef struct {U type;H next;U flags;U family,count;float *weights;} Queue;
typedef struct {U type;H next;U flags;U queues;Queue *queue;U layers;H names;U count;const char **extensions;H features;} Dev;
typedef struct {U type;H next;U flags;H surface;U count,format,color;Extent extent;U layers,usage,sharing,n;H families;U transform,alpha,mode,clip;H old;} Swap;
typedef struct {U type;H next;U count;H *wait;U n;H *swap;U *index;H results;} Present;
typedef struct {U type;H next;U a,b,oldLayout,newLayout,src,dst;H image;U aspect,level,nlevels,layer,nlayers;} Barrier;
typedef struct {U type;H next;U nwait;H wait,stages;U n;H *cmd;U nsignal;H signals;} Submit;
extern int vkCreateInstance(),vkEnumeratePhysicalDevices(),vkCreateDevice(),vkCreateSwapchainKHR(),vkGetPhysicalDeviceSurfaceFormatsKHR(),vkAcquireNextImageKHR(),vkCreateFence(),vkWaitForFences(),vkResetFences(),vkQueueWaitIdle(),vkGetSwapchainImagesKHR(),vkCreateCommandPool(),vkAllocateCommandBuffers(),vkBeginCommandBuffer(),vkEndCommandBuffer(),vkQueueSubmit();
extern void vkGetDeviceQueue(),vkCmdPipelineBarrier(),vkDestroyFence(),vkDestroyCommandPool(),vkDestroySwapchainKHR(),vkDestroyDevice(),vkDestroySurfaceKHR(),vkDestroyInstance();
extern int (*vkGetInstanceProcAddr())();
extern int (*vkGetDeviceProcAddr())();
#define CHECK(x) do{int rc=(x);if(rc){fprintf(stderr,"line %d, status %d\n",__LINE__,rc);return 1;}}while(0)
int main(int argc,char **argv){
    H i=0,p=0,d=0,q=0,s=0,c=0,f=0,pool=0;
    const char *ext[]={"VK_KHR_surface","VK_EXT_headless_surface"};
    Inst info={1,NULL,0,NULL,0,NULL,2,ext};
    CHECK(vkCreateInstance(&info,NULL,&i));
    U n=1;
    CHECK(vkEnumeratePhysicalDevices(i,&n,&p));
    Info surface={1000256000,NULL,0};
    CHECK(vkGetInstanceProcAddr(i,"vkCreateHeadlessSurfaceEXT")(i,&surface,NULL,&s));
    float one=1;
    Queue queue={2,NULL,0,0,1,&one};
    const char *devext="VK_KHR_swapchain";
    Dev dev={3,NULL,0,1,&queue,0,NULL,1,&devext,NULL};
    CHECK(vkCreateDevice(p,&dev,NULL,&d));
    vkGetDeviceQueue(d,0,0,&q);
    U formats[64];n=32;
    CHECK(vkGetPhysicalDeviceSurfaceFormatsKHR(p,s,&n,formats));
    Swap sw={1000001000,NULL,0,s,4,formats[0],formats[1],{96,96},1,16,0,0,NULL,1,1,2,1,NULL};
    CHECK(vkCreateSwapchainKHR(d,&sw,NULL,&c));
    Info fi={8,NULL,0};
    CHECK(vkCreateFence(d,&fi,NULL,&f));
    H images[16],cmd[16];n=16;
    CHECK(vkGetSwapchainImagesKHR(d,c,&n,images));
    struct { U type; H next; U flags,queue; } pi={39,NULL,0,0};
    CHECK(vkCreateCommandPool(d,&pi,NULL,&pool));
    struct { U type; H next,pool; U level,n; } ai={40,NULL,pool,0,n};
    CHECK(vkAllocateCommandBuffers(d,&ai,cmd));
    for(U j=0;j<n;j++){
        struct { U type;H next;U flags;H inh; } bi={42,NULL,0,NULL};
        CHECK(vkBeginCommandBuffer(cmd[j],&bi));
        Barrier b={45,NULL,0,0,0,1000001002,~0u,~0u,images[j],1,0,1,0,1};
        vkCmdPipelineBarrier(cmd[j],1,8192,0,0,NULL,0,NULL,1,&b);
        CHECK(vkEndCommandBuffer(cmd[j]));
    }
    int (*present)()=vkGetDeviceProcAddr(d,"vkQueuePresentKHR");
    U idx=0;
    Present pr={1000001001,NULL,0,NULL,1,&c,&idx,NULL};
    for(int k=0;k<(argc>1?atoi(argv[1]):160);k++){
        CHECK(vkAcquireNextImageKHR(d,c,~(uint64_t)0,NULL,f,&idx));
        CHECK(vkWaitForFences(d,1,&f,1,~(uint64_t)0));
        CHECK(vkResetFences(d,1,&f));
        Submit submit={4,NULL,0,NULL,NULL,1,&cmd[idx],0,NULL};
        CHECK(vkQueueSubmit(q,1,&submit,NULL));
        CHECK(present(q,&pr));
        CHECK(vkQueueWaitIdle(q));
        usleep(argc>2?atoi(argv[2]):12000);
    }
    puts("OK");
    vkDestroyCommandPool(d,pool,NULL);
    vkDestroyFence(d,f,NULL);
    vkDestroySwapchainKHR(d,c,NULL);
    vkDestroyDevice(d,NULL);
    vkDestroySurfaceKHR(i,s,NULL);
    vkDestroyInstance(i,NULL);
}
